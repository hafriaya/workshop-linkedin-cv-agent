"""
RecruiterReviewer agent definition.

Uses Google ADK's LlmAgent with the RecruiterReviewer persona and the
score_cv function tool. Stores its output in session.state["cv_review"]
via the output_key mechanism.
"""

from google.adk.agents import LlmAgent
from google.adk.planners import BuiltInPlanner
from google.genai import types

from core.config import settings
from prompts.recruiter_reviewer import (
    RECRUITER_REVIEWER_PERSONA,
    RECRUITER_REVIEWER_INSTRUCTION,
)
from tools.scoring import score_cv


def create_recruiter_reviewer_agent() -> LlmAgent:
    """
    Factory function for the RecruiterReviewer agent.

    Returns a fully configured LlmAgent that:
    - Acts as a Senior Technical Recruiter
    - Uses the score_cv tool to produce structured evaluation
    - Writes its final response to session.state["cv_review"]
    """
    return LlmAgent(
        name="recruiter_reviewer",
        model=settings.LLM_MODEL,
        description=(
            "Senior Recruiter and Hiring Manager that evaluates CVs "
            "with honest scoring and actionable feedback."
        ),
        instruction=(
            f"{RECRUITER_REVIEWER_PERSONA}\n\n"
            f"{RECRUITER_REVIEWER_INSTRUCTION}"
        ),
        tools=[score_cv],
        # Disable built-in "thinking" on Gemini 2.5+. See career_strategist.py
        # for the rationale — without this, `output_key` captures empty text
        # and `state["cv_review"]` is missing, so the score falls back to 75.
        planner=BuiltInPlanner(
            thinking_config=types.ThinkingConfig(thinking_budget=0)
        ),
        output_key="cv_review",
    )
