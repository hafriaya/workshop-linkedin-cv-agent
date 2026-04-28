"""
CV review / scoring schema.

Represents the structured output from the RecruiterReviewer agent.
"""

from pydantic import BaseModel, Field


class ScoreBreakdown(BaseModel):
    """Granular scoring across four evaluation axes."""

    relevance: int = Field(ge=0, le=100, description="How relevant to the target job")
    impact: int = Field(ge=0, le=100, description="Achievement-oriented language quality")
    structure: int = Field(ge=0, le=100, description="Layout and readability")
    keywords: int = Field(ge=0, le=100, description="ATS keyword coverage")


class ReviewSchema(BaseModel):
    """Complete CV review produced by the RecruiterReviewer agent."""

    score: int = Field(ge=0, le=100)
    breakdown: ScoreBreakdown
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    feedback: str = ""
