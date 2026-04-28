# LinkedIn CV Generator — ADK Agent

The Google [Agent Development Kit (ADK)](https://google.github.io/adk-docs/)
backend powering the LinkedIn CV Generator workshop demo.
This is the **interesting part** of the project — the agent that parses
LinkedIn profiles, analyzes job offers, and rewrites CVs.

> Companion Chrome extension (install-only):
> https://github.com/hafriaya/workshop-linkedin-cv-extension-demo

## What it does

- Parses raw LinkedIn profile data into a structured CV.
- Tailors the CV to a specific job offer.
- Iterates on the result based on reviewer feedback until the CV passes a
  configurable quality bar.

## Architecture

```
                  ┌─────────────────────────────────────────┐
HTTP request ───▶ │ FastAPI  (api/routes.py)                │
                  └─────────────────────────────────────────┘
                                   │
                                   ▼
                  ┌─────────────────────────────────────────┐
                  │ CVPipeline  (orchestrator/cv_pipeline)  │
                  │   ADK SequentialAgent                   │
                  │   ┌─────────────────────────────────┐   │
                  │   │ CareerStrategistAgent           │   │
                  │   │   tool: format_cv               │   │
                  │   └─────────────────────────────────┘   │
                  │                  │                      │
                  │                  ▼                      │
                  │   ┌─────────────────────────────────┐   │
                  │   │ RecruiterReviewerAgent          │   │
                  │   │   tool: score_cv                │   │
                  │   └─────────────────────────────────┘   │
                  │                                         │
                  │   loop while score < QUALITY_THRESHOLD  │
                  │                & iter  < MAX_ITERATIONS │
                  └─────────────────────────────────────────┘
                                   │
                                   ▼
                          structured CVResponse
```

Each request gets a fresh in-memory ADK session. On a sub-threshold score,
the orchestrator builds an improvement context (previous score, feedback,
suggested improvements) and re-runs the pipeline in a new session — so each
iteration is isolated from the previous one's chain-of-thought.

## Project layout

```
.
├── main.py                # FastAPI entrypoint
├── requirements.txt
├── .env.example           # copy to .env and fill in GOOGLE_API_KEY
├── agents/                # ADK agent factories (strategist, reviewer)
├── api/                   # FastAPI routers
├── core/                  # config + logging
├── orchestrator/          # CVPipeline (multi-agent runner + improvement loop)
├── prompts/               # system prompts per agent
├── schemas/               # Pydantic request/response models
├── services/              # service layer used by routes
└── tools/                 # ADK tools (format_cv, score_cv, prompt builder)
```

## Quick start

Requires Python 3.11+ (developed against 3.14).

```bash
# 1. Clone
git clone https://github.com/hafriaya/workshop-linkedin-cv-agent.git
cd workshop-linkedin-cv-agent

# 2. Install
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Configure
cp .env.example .env
# edit .env — set GOOGLE_API_KEY (get one at https://aistudio.google.com/apikey)

# 4. Run
uvicorn main:app --reload --port 8000
# or:  python main.py
```

The server listens on `http://localhost:8000`.
Interactive API docs: <http://localhost:8000/docs>.

Then point the [companion Chrome extension](https://github.com/hafriaya/workshop-linkedin-cv-extension-demo)
at `http://localhost:8000` in its settings panel.

## Endpoints

| Method | Path           | Description |
| ------ | -------------- | ----------- |
| GET    | `/health`      | Health check used by the extension |
| POST   | `/generate-cv` | Generate a base CV from a profile (job optional) |
| POST   | `/adapt-cv`    | Tailor a CV to a specific job (job required) |
| POST   | `/review-cv`   | Score an existing CV |

## Environment variables

All settings live in `.env` (see `.env.example`):

| Var                 | Purpose                                                     | Required | Default            |
| ------------------- | ----------------------------------------------------------- | :------: | ------------------ |
| `GOOGLE_API_KEY`    | Gemini API key. Get one at <https://aistudio.google.com/apikey>. | ✅ | _(none)_           |
| `LLM_MODEL`         | Any Gemini model the key has access to.                     |          | `gemini-2.5-flash` |
| `QUALITY_THRESHOLD` | Reviewer score (0–100) at which the loop stops early.        |          | `80`               |
| `MAX_ITERATIONS`    | Max generate→review cycles per request.                      |          | `3`                |
| `HOST`              | Uvicorn bind host.                                           |          | `0.0.0.0`          |
| `PORT`              | Uvicorn bind port.                                           |          | `8000`             |
| `DEBUG`             | Enables uvicorn auto-reload.                                 |          | `True`             |

## Workshop

Slides and walkthrough are linked in the latest [Release notes](https://github.com/hafriaya/workshop-linkedin-cv-agent/releases).

## License

MIT — see [LICENSE](LICENSE).
