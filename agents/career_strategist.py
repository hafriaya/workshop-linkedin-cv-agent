"""
CareerStrategist agent definition.

Uses Google ADK's LlmAgent with the CareerStrategist persona and the
format_cv function tool. Stores its output in session.state["generated_cv"]
via the output_key mechanism.
"""

from google.adk.agents import LlmAgent
from google.adk.planners import BuiltInPlanner
from google.genai import types

from core.config import settings
from prompts.career_strategist import (
    CAREER_STRATEGIST_PERSONA,
    CAREER_STRATEGIST_INSTRUCTION,
)
from tools.cv_formatter import format_cv


def create_career_strategist_agent() -> LlmAgent:
    """
    Factory function for the CareerStrategist agent.

    Returns a fully configured LlmAgent that:
    - Acts as a Senior Career Strategist
    - Uses the format_cv tool to produce structured output
    - Writes its final response to session.state["generated_cv"]
    """
    return LlmAgent(
        name="career_strategist",
        model=settings.LLM_MODEL,
        description=(
            "Senior Career Strategist that transforms LinkedIn profile data "
            "into tailored, achievement-focused professional CVs."
        ),
        instruction=(
            f"{CAREER_STRATEGIST_PERSONA}\n\n"
            f"{CAREER_STRATEGIST_INSTRUCTION}"
        ),
        tools=[format_cv],
        # Disable built-in "thinking" on Gemini 2.5+. With thinking on, the
        # model emits `thought_signature` / `function_call` parts but often no
        # final plain-text response, so ADK's `output_key` captures an empty
        # string and downstream `state["generated_cv"]` is empty.
        planner=BuiltInPlanner(
            thinking_config=types.ThinkingConfig(thinking_budget=0)
        ),
        output_key="generated_cv",
    )
