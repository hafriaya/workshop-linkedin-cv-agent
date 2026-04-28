"""
CV Service — business logic layer.

Bridges the FastAPI API routes to the agent orchestration pipeline.
Stateless: each call runs an independent pipeline execution.
"""

from __future__ import annotations

import json
from typing import Optional
import uuid

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from core.config import settings
from core.logging import logger
from orchestrator.cv_pipeline import CVPipeline
from schemas.api import CVResponse
from schemas.job import JobSchema
from schemas.profile import ProfileSchema
from tools.scoring import score_cv
from prompts.recruiter_reviewer import (
    RECRUITER_REVIEWER_PERSONA,
    RECRUITER_REVIEWER_INSTRUCTION,
)


class CVService:
    """
    Stateless service that exposes CV generation and review capabilities.

    Methods:
        generate_cv — Full pipeline: generate + review (+ optional improvement loop)
        review_cv   — Standalone CV review without generation
    """

    def __init__(self) -> None:
        self.pipeline = CVPipeline()
        logger.info("CVService initialized.")

    async def generate_cv(
        self,
        profile: ProfileSchema,
        job: Optional[JobSchema] = None,
    ) -> CVResponse:
        """
        Generate a CV from profile data, optionally tailored to a job.

        Runs the full CareerStrategist → RecruiterReviewer pipeline.
        """
        logger.info(
            "generate_cv called | name=%s | job=%s",
            profile.name,
            job.title if job else "None",
        )

        result = await self.pipeline.run(profile=profile, job=job)

        return CVResponse(
            cv=result["cv"],
            score=result["score"],
            feedback=result["feedback"],
            breakdown=result.get("breakdown"),
            strengths=result.get("strengths", []),
            improvements=result.get("improvements", []),
            iterations=result.get("iterations", 1),
        )

    async def review_cv(
        self,
        cv_text: str,
        job: Optional[JobSchema] = None,
    ) -> dict:
        """
        Standalone CV review — evaluates an existing CV without generating a new one.

        Uses only the RecruiterReviewer agent.
        """
        logger.info("review_cv called | cv_length=%d", len(cv_text))

        # Create a standalone reviewer agent
        reviewer = LlmAgent(
            name="standalone_reviewer",
            model=settings.LLM_MODEL,
            description="Standalone CV reviewer for evaluation-only requests.",
            instruction=(
                f"{RECRUITER_REVIEWER_PERSONA}\n\n"
                f"{RECRUITER_REVIEWER_INSTRUCTION}"
            ),
            tools=[score_cv],
            output_key="cv_review",
        )

        # Set up ADK runtime
        session_service = InMemorySessionService()
        runner = Runner(
            agent=reviewer,
            app_name="cv_review_standalone",
            session_service=session_service,
        )

        user_id = f"reviewer_{uuid.uuid4().hex[:8]}"
        session = await session_service.create_session(
            app_name="cv_review_standalone",
            user_id=user_id,
        )

        # Build the review message
        review_message = f"# CV Review Request\n\nPlease review the following CV:\n\n{cv_text}"
        if job:
            review_message += (
                f"\n\n## Target Job\n"
                f"Title: {job.title}\n"
                f"Company: {job.company}\n"
                f"Description: {job.description}"
            )

        content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=review_message)],
        )

        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=content,
        ):
            pass  # Process all events

        # Extract review from session state
        state = session.state or {}
        review_raw = state.get("cv_review", {})

        if isinstance(review_raw, dict):
            review_data = review_raw.get("review", review_raw)
        else:
            review_data = {"score": 0, "feedback": str(review_raw)}

        return review_data
