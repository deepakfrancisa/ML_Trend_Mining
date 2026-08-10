"""In-memory state shared across the FastAPI process. A single-process,
single-instance store is fine for local/dev deployment (see plan notes on
skipping Celery/Redis for this project's scope)."""

JOB_STORE: dict[int, dict] = {}
EXPLAIN_CACHE: dict[int, dict] = {}
