# AgentSights

**Voice-AI call analysis for support teams.** Upload a recording and get a transcript, who said what, how the customer's mood changed, a quality score with quoted evidence, coaching tips, and weekly or monthly reports.

**Live demo:** https://agent-sights.vercel.app/ (use the one-click demo accounts on the login page)

> This is a portfolio project, built end to end by one person. The hosted demo replays analyses that the real pipeline computed on synthetic sample calls, because free hosting cannot run the AI models. See [Honest limits](#honest-limits).

## What it does

| Role | What they see |
| --- | --- |
| **Agent** | Their own calls and reports. Upload a call, watch the analysis progress step by step, then listen and read the transcript side by side. |
| **Head of department** | Their team's calls, scores and reports. |
| **Admin** | The whole company: users, departments and all calls. |

Each analysed call shows:

- A short summary, intent and whether the issue was resolved
- **Customer mood shift** (for example negative to positive)
- **Talk ratio**, **longest silence**, **interruptions** and **speaking pace**
- A quality score with rubric criteria and quoted evidence
- Strengths, things to improve and coaching tips
- A "Listen and compare" player that follows the transcript line by line

Weekly and monthly reports add resolution rate, mood shift counts, score distribution and a short list of **calls to review first**.

## How it works

```
recording → Whisper (transcript) → pyannote (who spoke when)
          → behavioural metrics (talk ratio, silences, interruptions)
          → sentiment (LLM, with a local zero-shot fallback)
          → LLM analysis (summary, rubric, coaching)
          → deterministic scoring
```

The LLM judges and explains. **Plain, tested code computes every number** (scores, ratios, KPIs), so results are reproducible and unit-testable. Report KPIs are computed from stored call results with no extra LLM calls.

```
Browser ── Next.js ──(same-origin /api proxy)──> Django REST API ──> PostgreSQL
                                                      │
                                                      └─> Redis ─> Celery worker (AI pipeline)
```

## Tech stack

- **Backend:** Django 5, Django REST Framework, Celery, Redis, PostgreSQL (SQLite fallback)
- **AI:** faster-whisper, pyannote, Hugging Face zero-shot, an OpenAI-compatible LLM API (for example Groq)
- **Frontend:** Next.js (React 19), TypeScript, Tailwind, zustand, axios
- **Ops:** Docker Compose, GitHub Actions CI

## Decisions worth a look

- **JWT in httpOnly cookies** with SameSite=Lax. The frontend proxies `/api` so both share one site.
- **Hidden objects return 404, not 403**, so users cannot discover calls they may not see.
- **Deterministic scoring** on top of LLM output, with tests for the scoring code.
- **Live progress per pipeline step** with timers, and retries for stuck calls.
- **Demo mode** that needs only Django, SQLite and Next.js (no Celery, Redis or models).

## Run it locally

Requirements: Docker Desktop (about 8 GB RAM or more for the AI models).

```bash
# 1. Configure (never commit real keys)
cp backend/api/.env.example backend/api/.env   # then edit values

# 2. Start everything: db, redis, migrate, web, worker, beat
docker compose up --build

# 3. Frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The API runs on http://localhost:8000/api.

Useful settings (backend environment variables):

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django secret (required when `DEBUG` is off) |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | LLM provider for sentiment and analysis |
| `WHISPER_MODEL` | Whisper model size |
| `HF_TOKEN` | Hugging Face token for pyannote |
| `DEMO_MODE=1` | Replay precomputed analyses (no AI models needed) |

## Run the hosted-demo mode (no AI models)

```bash
cd backend/api
pip install -r requirements.txt
DEMO_MODE=1 DEBUG=1 python manage.py migrate
DEMO_MODE=1 DEBUG=1 python manage.py seed_demo
DEMO_MODE=1 DEBUG=1 python manage.py runserver
```

In demo mode an upload is matched by SHA-256 to a precomputed analysis in `backend/api/demo/demo_calls.json`. Unknown files are refused. `seed_demo` creates the demo company and users, and `export_demo <agent>` regenerates the fixture from real analyses.

## Tests

```bash
cd backend/api
pip install -r requirements.txt -r requirements-dev.txt
DEBUG=1 python manage.py test
```

```bash
cd frontend
npx tsc --noEmit
```

## Honest limits

- The hosted demo does not run the models. It replays real analyses of 8 synthetic sample calls.
- Sentiment labels have not been checked against a human-labelled set yet.
- Speaker separation can be wrong on short or noisy calls.
- No payments, billing or multi-tenant admin tooling: this is a demo, not a product.

## Project layout

```
backend/api/   Django project (calls, reports, users, companies, ai pipeline, demo fixtures)
frontend/      Next.js app (landing, dashboards, call details, reports)
docs/          Architecture notes and deployment guides
```
