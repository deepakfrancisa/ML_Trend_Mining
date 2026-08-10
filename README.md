# Research Mining: Emerging Trends in Machine Learning (BERTopic + Explainable AI)

A full-stack research-mining platform: upload a CSV of ML research papers, and
the system runs preprocessing → Sentence-BERT embeddings → BERTopic topic
modeling → trend analysis → SHAP/LIME explainability → research-gap/suggestion
generation → an interactive dashboard, PDF export, and a local-LLM AI research
assistant.

## Architecture

```
frontend/       Next.js 14 (App Router, TypeScript, Tailwind, Recharts)
backend/        Django + Django REST Framework — auth, datasets, analysis
                orchestration, PDF export, AI assistant, admin API
ml-service/     FastAPI — preprocessing, BERTopic, trends, explainability
                (ports the pipeline in the root-level *.py scripts below)
data/, outputs/ Legacy prototype data + a fitted BERTopic model, used to seed
                a demo account so there's an instantly viewable analysis
```

Django orchestrates: it creates an `Analysis` row, POSTs the dataset path +
column mapping to the FastAPI `/process` endpoint, and gets called back on
`/api/internal/analysis/{id}/callback/` (shared-secret auth) when the pipeline
finishes, at which point it persists Topics/Keywords/Trends/Relationships/
ResearchGaps/Suggestions/Summary. The frontend polls `/api/analysis/{id}/status/`
while a job runs.

The root-level `preprocessing.py`, `topic_modeling.py`, `trend_analysis.py`,
`xai_explain.py` and the Flask app (`app_flask.py`) are the original
single-user prototype this platform was built from — `ml-service/app/pipeline/`
contains the parameterized versions actually used by the running system.

## Prerequisites

- Python 3.11 (venv already at `.venv/`)
- PostgreSQL (running locally; see `backend/.env` for connection settings)
- Node.js 18+ / npm (for the frontend — install from nodejs.org if you don't have it)
- [Ollama](https://ollama.com) with the `llama3.2:3b` model pulled, for the AI Assistant

## Running it locally

Three processes need to run at once: Django (8000), the FastAPI ml-service
(8001), and Next.js (3000).

### Option A — VS Code tasks (recommended, stays inside VS Code)

Open this folder in VS Code, then **Terminal → Run Task… → Start All
Services** (or press `Ctrl+Shift+B`, since it's the default build task). This
opens three dedicated terminal panels *inside* VS Code's integrated
terminal — no separate OS windows. To stop everything, click the trash-can
icon on each terminal panel, or run **Terminal → Kill All Terminals**.

First time only:
```bash
cd backend && ../.venv/Scripts/python.exe manage.py migrate
cd ../frontend && npm install
```

### Option B — manual, three terminals

```bash
# 1. Django backend (http://127.0.0.1:8000)
cd backend
../.venv/Scripts/python.exe manage.py migrate   # first time only
../.venv/Scripts/python.exe manage.py runserver 127.0.0.1:8000

# 2. FastAPI ML service (http://127.0.0.1:8001)
cd ml-service
../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

# 3. Next.js frontend (http://localhost:3000)
cd frontend
npm install   # first time only
npm run dev
```

Only run one frontend instance at a time — if port 3000 is already taken,
Next.js silently falls back to 3001/3002/etc., which breaks login (Django's
CORS config only allows `http://localhost:3000`).

Ollama needs to be running separately (`ollama serve`, or it runs automatically
as a background service once installed) with the model pulled:

```bash
ollama pull llama3.2:3b
```

### Demo account

A demo dataset + fully computed analysis (44,998 ArXiv cs.LG papers, 49 topics)
is pre-seeded so you can explore the dashboard immediately without waiting for
BERTopic to fit:

```
python manage.py seed_demo_dataset   # run once, from backend/
```

Login: `demo@research-mining.local` / `DemoResearch2026!`

### Admin account

Create one via the shell (there's no self-serve admin signup, by design):

```python
python manage.py shell -c "
from accounts.models import User
User.objects.create_user(email='admin@example.com', password='...', name='Admin',
    designation=User.Designation.HOD, institution='...', role=User.Role.ADMIN, is_staff=True)
"
```

Then sign in at `/admin/login` in the frontend.

## Running tests

```bash
cd backend
../.venv/Scripts/python.exe manage.py test
```

40 tests cover registration/login validation, dataset upload/validation,
column mapping, per-user data isolation, analysis-start authorization, the
ML-service callback's auth, PDF export, the AI assistant endpoint, and admin
access control.

## Notes on the original prototype scripts

BERTopic itself is a clustering pipeline, not a classifier, so it isn't
directly SHAP/LIME-explainable out of the box. The explainability module
trains a TF-IDF + Logistic Regression classifier to reproduce BERTopic's topic
assignments, then runs SHAP and LIME against *that* classifier to surface the
keywords driving each paper's topic assignment.

To refresh the demo data with newer ArXiv papers:

```bash
python arxiv_collector.py --start_year 2024 --end_year 2026 --out data/arxiv_recent.csv
```
