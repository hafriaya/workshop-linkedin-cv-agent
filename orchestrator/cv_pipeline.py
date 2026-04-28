"""
CV Generation Pipeline — Orchestrator.

Coordinates the multi-agent pipeline using ADK's SequentialAgent:
  1. CareerStrategistAgent → generates a tailored CV
  2. RecruiterReviewerAgent → evaluates and scores the CV

Supports an optional improvement loop:
  If score < QUALITY_THRESHOLD, the pipeline re-runs with reviewer feedback
  appended to the context (up to MAX_ITERATIONS total cycles).
"""

from __future__ import annotations

import json
from typing import Dict, List, Optional
import uuid

from google.adk.agents import SequentialAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.career_strategist import create_career_strategist_agent
from agents.recruiter_reviewer import create_recruiter_reviewer_agent
from core.config import settings
from core.logging import logger
from schemas.job import JobSchema
from schemas.profile import ProfileSchema
from tools.prompt_builder import build_cv_context, build_improvement_context


APP_NAME = "cv_generator"


class CVPipeline:
    """
    Orchestrates the multi-agent CV generation pipeline.

    Architecture:
        SequentialAgent("cv_generation_pipeline")
          ├─ CareerStrategistAgent  → state["generated_cv"]
          └─ RecruiterReviewerAgent → state["cv_review"]

    Each request creates a fresh InMemorySession (stateless MVP).
    The improvement loop creates new sessions per iteration to avoid
    context pollution from previous attempts.
    """

    def __init__(self) -> None:
        self.session_service = InMemorySessionService()

        # Create agent instances
        self.strategist = create_career_strategist_agent()
        self.reviewer = create_recruiter_reviewer_agent()

        # Build the sequential pipeline
        self.pipeline_agent = SequentialAgent(
            name="cv_generation_pipeline",
            sub_agents=[self.strategist, self.reviewer],
        )

        # Initialize the ADK Runner
        self.runner = Runner(
            agent=self.pipeline_agent,
            app_name=APP_NAME,
            session_service=self.session_service,
        )

        logger.info(
            "CVPipeline initialized | model=%s | threshold=%d | max_iter=%d",
            settings.LLM_MODEL,
            settings.QUALITY_THRESHOLD,
            settings.MAX_ITERATIONS,
        )

    async def run(
        self,
        profile: ProfileSchema,
        job: Optional[JobSchema] = None,
    ) -> dict:
        """
        Execute the full CV generation + review pipeline.

        Args:
            profile: User's LinkedIn profile data.
            job: Optional target job description.

        Returns:
            dict with keys: cv, score, feedback, breakdown,
            strengths, improvements, iterations.
        """
        # Build the initial context message
        profile_json = profile.model_dump_json(indent=2)
        job_json = job.model_dump_json(indent=2) if job else ""
        original_context = build_cv_context(profile_json, job_json)

        best_result: Optional[dict] = None
        iterations = 0

        for iteration in range(settings.MAX_ITERATIONS):
            iterations += 1
            logger.info("Pipeline iteration %d/%d", iterations, settings.MAX_ITERATIONS)

            # On subsequent iterations, prepend improvement feedback
            if iteration > 0 and best_result:
                user_message = build_improvement_context(
                    previous_score=best_result["score"],
                    feedback=best_result["feedback"],
                    improvements=best_result["improvements"],
                    original_context=original_context,
                )
            else:
                user_message = original_context

            # Create a fresh session for each iteration
            user_id = f"user_{uuid.uuid4().hex[:8]}"
            session = await self.session_service.create_session(
                app_name=APP_NAME,
                user_id=user_id,
            )

            # Execute the pipeline
            content = types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_message)],
            )

            # Capture the structured outputs of `format_cv` and `score_cv`
            # directly from the event stream. This is more reliable than
            # relying on `output_key`, because Gemini 2.5+ models often emit
            # only `thought_signature` / `function_call` parts after a tool
            # call and no final plain text — which would leave
            # session.state["generated_cv"] / ["cv_review"] empty.
            tool_outputs: dict[str, dict] = {}
            async for event in self.runner.run_async(
                user_id=user_id,
                session_id=session.id,
                new_message=content,
            ):
                for fn_response in event.get_function_responses():
                    # `fn_response.response` is the dict our tool returned.
                    if fn_response.name and isinstance(
                        fn_response.response, dict
                    ):
                        tool_outputs[fn_response.name] = fn_response.response

            # Extract results — prefer the tool function-response payloads
            # captured from the event stream, fall back to session state.
            result = self._extract_results(session, tool_outputs)
            logger.info(
                "Iteration %d complete | score=%d | cv_length=%d",
                iterations,
                result["score"],
                len(result["cv"]),
            )

            # Track the best result across iterations
            if best_result is None or result["score"] > best_result["score"]:
                best_result = result

            # Break early if quality threshold is met
            if result["score"] >= settings.QUALITY_THRESHOLD:
                logger.info(
                    "Quality threshold met (%d >= %d) — stopping.",
                    result["score"],
                    settings.QUALITY_THRESHOLD,
                )
                break

        if best_result is None:
            best_result = {
                "cv": "",
                "score": 0,
                "feedback": "Pipeline produced no results.",
                "breakdown": None,
                "strengths": [],
                "improvements": [],
            }

        best_result["iterations"] = iterations
        return best_result

    def _extract_results(
        self,
        session,
        tool_outputs: Optional[Dict[str, dict]] = None,
    ) -> dict:
        """
        Extract CV and review data from this iteration.

        Sources, in priority order:
          1. `tool_outputs` — function-response dicts harvested from the
             ADK event stream (`format_cv`, `score_cv`). This is the
             primary source and matches the tools' actual return shape.
          2. `session.state["generated_cv"]` / `["cv_review"]` — populated
             by ADK's `output_key` from each agent's final text response.
             May be empty for thinking-capable Gemini 2.5+ models.
        """
        tool_outputs = tool_outputs or {}
        state = session.state or {}

        # ── Extract CV text ────────────────────────────────────────────
        cv_text = ""
        cv_tool = tool_outputs.get("format_cv")
        if isinstance(cv_tool, dict):
            cv_data = cv_tool.get("cv") if cv_tool.get("status") == "success" else None
            if isinstance(cv_data, dict):
                cv_text = cv_data.get("raw_text") or json.dumps(cv_data, indent=2)

        if not cv_text:
            cv_raw = state.get("generated_cv", "")
            if isinstance(cv_raw, dict):
                cv_data = cv_raw.get("cv", cv_raw)
                if isinstance(cv_data, dict):
                    cv_text = cv_data.get("raw_text") or json.dumps(cv_data, indent=2)
                else:
                    cv_text = str(cv_data)
            else:
                cv_text = str(cv_raw)

        # ── Extract review data ────────────────────────────────────────
        score = 75  # Sensible default
        feedback = ""
        breakdown = None
        strengths: list[str] = []
        improvements: list[str] = []

        review_data: Optional[dict] = None
        review_tool = tool_outputs.get("score_cv")
        if isinstance(review_tool, dict) and review_tool.get("status") == "success":
            candidate = review_tool.get("review")
            if isinstance(candidate, dict):
                review_data = candidate

        if review_data is None:
            review_raw = state.get("cv_review", "")
            if isinstance(review_raw, dict):
                candidate = review_raw.get("review", review_raw)
                if isinstance(candidate, dict):
                    review_data = candidate
                else:
                    feedback = str(candidate)
            elif isinstance(review_raw, str) and review_raw:
                feedback = review_raw

        if review_data is not None:
            score = review_data.get("score", 75)
            feedback = review_data.get("feedback", feedback)
            breakdown = review_data.get("breakdown")
            strengths = review_data.get("strengths", [])
            improvements = review_data.get("improvements", [])

        return {
            "cv": cv_text,
            "score": score,
            "feedback": feedback,
            "breakdown": breakdown,
            "strengths": strengths,
            "improvements": improvements,
        }
