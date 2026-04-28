"""
FastAPI route definitions.

Endpoints:
  GET  /health       — Health check (used by Chrome extension)
  POST /generate-cv  — Generate a base CV from profile data
  POST /adapt-cv     — Adapt CV to a specific job description
  POST /review-cv    — Standalone CV review (optional)
"""

from __future__ import annotations

import asyncio
import re

from fastapi import APIRouter, HTTPException

from core.logging import logger
from schemas.api import CVRequest, AdaptRequest, CVResponse, ReviewRequest
from schemas.job import JobSchema

router = APIRouter()

# ── Lazy singleton ─────────────────────────────────────────────────────
# Initialized on first request to avoid import-time side effects
# (e.g., ADK model validation before env vars are loaded).

_cv_service = None


def get_cv_service():
    """Lazily initialize and return the CVService singleton."""
    global _cv_service
    if _cv_service is None:
        from services.cv_service import CVService

        _cv_service = CVService()
    return _cv_service


# ── Error handling ─────────────────────────────────────────────────────

MAX_RETRIES = 2
RETRY_BASE_DELAY = 5  # seconds


def _is_rate_limit_error(error: Exception) -> bool:
    """Check if an exception is a Gemini API rate limit error."""
    err_str = str(error)
    return "429" in err_str or "RESOURCE_EXHAUSTED" in err_str


def _extract_retry_delay(error: Exception) -> int:
    """Extract the recommended retry delay from a rate limit error."""
    match = re.search(r"retry in (\d+)", str(error), re.IGNORECASE)
    return int(match.group(1)) if match else RETRY_BASE_DELAY


async def _run_with_retry(coro_factory, description: str):
    """
    Run an async operation with automatic retry on rate limit errors.

    Args:
        coro_factory: A callable that returns a new coroutine each time.
        description: Human-readable label for logging.
    """
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return await coro_factory()
        except Exception as e:
            last_error = e

            if _is_rate_limit_error(e) and attempt < MAX_RETRIES:
                delay = _extract_retry_delay(e)
                logger.warning(
                    "%s — rate limit hit (attempt %d/%d), retrying in %ds...",
                    description, attempt, MAX_RETRIES, delay,
                )
                await asyncio.sleep(delay)
            else:
                raise

    raise last_error  # Should never reach here, but safety net


# ── Routes ─────────────────────────────────────────────────────────────


@router.get("/health")
async def health_check():
    """
    Health check endpoint.

    Used by the Chrome extension to verify backend connectivity.
    """
    return {"status": "ok", "service": "cv-generator-backend"}


@router.post("/generate-cv", response_model=CVResponse)
async def generate_cv(request: CVRequest):
    """
    Generate a base CV from LinkedIn profile data.

    Runs the full multi-agent pipeline:
      CareerStrategist → RecruiterReviewer (with optional improvement loop).

    Request body:
      - user: ProfileSchema (required)
      - job: JobSchema (optional — if provided, CV is tailored to the job)

    Returns:
      CVResponse with generated CV, score, feedback, and breakdown.
    """
    logger.info("POST /generate-cv | user=%s", request.user.name)

    try:
        service = get_cv_service()
        result = await _run_with_retry(
            lambda: service.generate_cv(profile=request.user, job=request.job),
            description="generate-cv",
        )
        return result
    except Exception as e:
        logger.error("generate_cv failed: %s", str(e), exc_info=True)
        if _is_rate_limit_error(e):
            raise HTTPException(
                status_code=429,
                detail=(
                    "Gemini API rate limit reached. Your free-tier quota is "
                    "temporarily exhausted. Please wait a minute and try again."
                ),
            )
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/adapt-cv", response_model=CVResponse)
async def adapt_cv(request: AdaptRequest):
    """
    Adapt CV to a specific job description.

    Same pipeline as /generate-cv but job is required.

    Request body:
      - user: ProfileSchema (required)
      - job: JobSchema (required)

    Returns:
      CVResponse with tailored CV, score, feedback, and breakdown.
    """
    logger.info(
        "POST /adapt-cv | user=%s | job=%s",
        request.user.name,
        request.job.title,
    )

    try:
        service = get_cv_service()
        result = await _run_with_retry(
            lambda: service.generate_cv(profile=request.user, job=request.job),
            description="adapt-cv",
        )
        return result
    except Exception as e:
        logger.error("adapt_cv failed: %s", str(e), exc_info=True)
        if _is_rate_limit_error(e):
            raise HTTPException(
                status_code=429,
                detail=(
                    "Gemini API rate limit reached. Your free-tier quota is "
                    "temporarily exhausted. Please wait a minute and try again."
                ),
            )
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/review-cv")
async def review_cv(request: ReviewRequest):
    """
    Standalone CV review — evaluate an existing CV without generating a new one.

    Request body:
      - cv: str (required — the CV text to review)
      - job: JobSchema (optional — for targeted evaluation)

    Returns:
      Review with score, breakdown, strengths, improvements, and feedback.
    """
    logger.info("POST /review-cv | cv_length=%d", len(request.cv))

    if not request.cv.strip():
        raise HTTPException(status_code=400, detail="CV text is required")

    try:
        service = get_cv_service()
        result = await _run_with_retry(
            lambda: service.review_cv(cv_text=request.cv, job=request.job),
            description="review-cv",
        )
        return result
    except Exception as e:
        logger.error("review_cv failed: %s", str(e), exc_info=True)
        if _is_rate_limit_error(e):
            raise HTTPException(
                status_code=429,
                detail=(
                    "Gemini API rate limit reached. Please wait a minute and try again."
                ),
            )
        raise HTTPException(status_code=500, detail=str(e))
