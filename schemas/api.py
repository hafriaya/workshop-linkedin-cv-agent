"""
API request / response schemas.

These define the HTTP contract between the Chrome extension and the backend.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from schemas.profile import ProfileSchema
from schemas.job import JobSchema
from schemas.review import ScoreBreakdown


# ── Requests ───────────────────────────────────────────────────────────


class CVRequest(BaseModel):
    """POST /generate-cv request body."""

    user: ProfileSchema
    job: Optional[JobSchema] = None


class AdaptRequest(BaseModel):
    """POST /adapt-cv request body."""

    user: ProfileSchema
    job: JobSchema


class ReviewRequest(BaseModel):
    """POST /review-cv request body."""

    cv: str
    job: Optional[JobSchema] = None


# ── Responses ──────────────────────────────────────────────────────────


class CVResponse(BaseModel):
    """Unified response for /generate-cv and /adapt-cv."""

    cv: str                                            # Full CV text (markdown)
    score: int = 0                                     # Overall score 0-100
    feedback: str = ""                                 # Human-readable feedback summary
    breakdown: Optional[ScoreBreakdown] = None          # Granular score breakdown
    strengths: List[str] = Field(default_factory=list)
    improvements: List[str] = Field(default_factory=list)
    iterations: int = 1                                # Number of generate→review cycles
