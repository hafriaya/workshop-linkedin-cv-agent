"""
CV Generator Backend — FastAPI Entry Point.

Multi-agent backend powered by Google ADK + Gemini.
Serves the LinkedIn CV Generator Chrome extension.

Usage:
    uvicorn main:app --reload --port 8000
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env using an explicit path (handles uvicorn --reload cwd issues)
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from core.config import settings
from core.logging import logger

# ── Ensure Google API key is available in os.environ for ADK ───────────
if settings.GOOGLE_API_KEY:
    os.environ["GOOGLE_API_KEY"] = settings.GOOGLE_API_KEY
    logger.info("✅ GOOGLE_API_KEY loaded (%d chars)", len(settings.GOOGLE_API_KEY))
else:
    logger.warning("⚠️  GOOGLE_API_KEY is NOT set — LLM calls will fail!")
    logger.warning("   Create .env (next to main.py) with: GOOGLE_API_KEY=your-key-here")

# ── Create FastAPI Application ─────────────────────────────────────────

app = FastAPI(
    title="CV Generator — Multi-Agent Backend",
    description=(
        "A production-grade multi-agent backend that generates tailored CVs "
        "using Google ADK (Agent Development Kit) with Gemini LLM. "
        "Features CareerStrategist and RecruiterReviewer agents in a "
        "sequential pipeline with optional iterative improvement."
    ),
    version="1.0.0",
)

# ── CORS — Chrome extension needs unrestricted access ──────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mount routes ───────────────────────────────────────────────────────

app.include_router(router)

# ── Startup event ──────────────────────────────────────────────────────


@app.on_event("startup")
async def startup_event():
    logger.info("=" * 60)
    logger.info("CV Generator Backend starting...")
    logger.info("  Model:     %s", settings.LLM_MODEL)
    logger.info("  Threshold: %d", settings.QUALITY_THRESHOLD)
    logger.info("  Max Iter:  %d", settings.MAX_ITERATIONS)
    logger.info("  Port:      %d", settings.PORT)
    logger.info("=" * 60)


# ── Run directly ───────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
