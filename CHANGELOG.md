# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-04-28

Initial public release for the workshop.

### Added
- FastAPI backend exposing `/health`, `/generate-cv`, `/adapt-cv`, `/review-cv`.
- Multi-agent pipeline built on Google ADK `SequentialAgent`:
  - `CareerStrategistAgent` — drafts a tailored CV from a LinkedIn profile
    (and optional job description).
  - `RecruiterReviewerAgent` — scores the CV and produces structured feedback
    (breakdown, strengths, improvements).
- Iterative improvement loop: re-runs the pipeline (up to `MAX_ITERATIONS`)
  when the reviewer score is below `QUALITY_THRESHOLD`, feeding back the
  previous review as additional context.
- ADK tools: `format_cv`, `score_cv`, plus a prompt builder for both the
  initial and improvement contexts.
- Pydantic v2 schemas for profile, job, CV, review, and HTTP request/response
  shapes.
- Automatic Gemini rate-limit (429) retry with backoff parsed from the API
  response.
- CORS open to `*` so the companion Chrome extension can call the backend
  directly from any origin.
- `.env`-driven configuration via `pydantic-settings`.

[1.0.0]: https://github.com/hafriaya/workshop-linkedin-cv-agent/releases/tag/v1.0.0
