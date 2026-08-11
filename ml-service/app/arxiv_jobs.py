"""
Background job that fetches papers from the arXiv search API and reports the
result back to Django via callback -- same "no Celery/Redis, background
thread + webhook" approach as jobs.py uses for the analysis pipeline.

Collection is hard time-boxed to comfortably finish within the platform's
2-minute dataset-preparation budget. Two safeguards work together:
  1. A soft deadline checked between fetched results, so a normally-streaming
     query stops promptly once DEADLINE_SECONDS have elapsed.
  2. A hard watchdog (thread.join(timeout=...)) around the whole fetch, so
     that even if the underlying HTTP call itself hangs (arXiv unreachable,
     network stall -- requests has no default timeout, so a soft check
     between results never gets a chance to run in that case) we still give
     up and report back with whatever was collected, instead of leaving the
     dataset stuck in "collecting" forever.
"""

import logging
import threading
import time

import arxiv
import pandas as pd
import requests

logger = logging.getLogger("ml-service.arxiv_jobs")

PAGE_SIZE = 100
DELAY_SECONDS = 3.0     # arXiv API asks for >=3s between page requests
NUM_RETRIES = 2
DEADLINE_SECONDS = 90   # hard fetch cutoff; leaves headroom under the 2-minute budget
DEFAULT_ALL_CAP = 1500  # results cap when no sample_size is given ("collect all")
MAX_CAP = 3000          # absolute cap regardless of requested sample_size


def _build_query(category: str, start_year: int, end_year: int) -> str:
    from_dt = f"{start_year}01010000"
    until_dt = f"{end_year}12312359"
    return f"cat:{category} AND submittedDate:[{from_dt} TO {until_dt}]"


def _post_callback(callback_url: str, token: str, payload: dict):
    try:
        resp = requests.post(
            callback_url,
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if not resp.ok:
            logger.error(
                "Django rejected arXiv collection callback for dataset %s: %s %s",
                payload.get("dataset_id"), resp.status_code, resp.text[:300],
            )
    except requests.RequestException:
        logger.exception("Failed to POST arXiv collection callback for dataset %s", payload.get("dataset_id"))


def _fetch_worker(category: str, start_year: int, end_year: int, max_results: int, records: list, errors: list):
    """Runs on its own thread so the caller can enforce a hard wall-clock
    timeout via Thread.join() even if a network call inside here blocks."""
    try:
        client = arxiv.Client(page_size=PAGE_SIZE, delay_seconds=DELAY_SECONDS, num_retries=NUM_RETRIES)
        search = arxiv.Search(
            query=_build_query(category, start_year, end_year),
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending,
        )
        deadline = time.time() + DEADLINE_SECONDS
        for result in client.results(search):
            records.append({
                "Title": result.title.replace("\n", " ").strip(),
                "Abstract": result.summary.replace("\n", " ").strip(),
                "Authors": ", ".join(a.name for a in result.authors),
                "Published_Date": result.published.strftime("%Y-%m-%d"),
                "Year": result.published.year,
                "Category": result.primary_category,
                "URL": result.entry_id,
            })
            if len(records) >= max_results or time.time() > deadline:
                break
    except Exception as exc:  # noqa: BLE001 - reported to the joining thread, not raised
        errors.append(str(exc))


def run_arxiv_collection(
    dataset_id: int,
    category: str,
    start_year: int,
    end_year: int,
    sample_size: int | None,
    callback_url: str,
    callback_token: str,
):
    records: list[dict] = []
    errors: list[str] = []
    max_results = min(sample_size * 3, MAX_CAP) if sample_size else DEFAULT_ALL_CAP

    worker = threading.Thread(
        target=_fetch_worker, args=(category, start_year, end_year, max_results, records, errors), daemon=True,
    )
    worker.start()
    worker.join(timeout=DEADLINE_SECONDS + 15)  # grace period beyond the worker's own soft deadline
    timed_out = worker.is_alive()
    if timed_out:
        logger.warning("arXiv fetch for dataset %s did not finish in time; using %d partial results", dataset_id, len(records))

    try:
        snapshot = list(records)  # append() is atomic under the GIL; a plain read is safe enough for a snapshot
        if not snapshot:
            message = errors[0] if errors else (
                "arXiv did not respond in time." if timed_out
                else "No papers were found for the selected category and year range."
            )
            _post_callback(callback_url, callback_token, {
                "dataset_id": dataset_id, "status": "failed", "error_message": message,
            })
            return

        df = pd.DataFrame(snapshot).drop_duplicates(subset=["Title"]).reset_index(drop=True)
        capped = timed_out or len(df) >= max_results
        if sample_size and len(df) > sample_size:
            df = df.sample(n=sample_size, random_state=42).reset_index(drop=True)

        _post_callback(callback_url, callback_token, {
            "dataset_id": dataset_id,
            "status": "completed",
            "records": df.to_dict(orient="records"),
            "papers_collected": int(len(df)),
            "capped": bool(capped),
        })

    except Exception as exc:
        logger.exception("arXiv collection post-processing failed for dataset %s", dataset_id)
        _post_callback(callback_url, callback_token, {
            "dataset_id": dataset_id, "status": "failed", "error_message": str(exc),
        })


def start_arxiv_collection_async(**kwargs):
    thread = threading.Thread(target=run_arxiv_collection, kwargs=kwargs, daemon=True)
    thread.start()
