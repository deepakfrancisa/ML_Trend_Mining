"""
Background jobs that fetch papers from the arXiv search API and report the
result back to Django via callback -- same "no Celery/Redis, background
thread + webhook" approach as jobs.py uses for the analysis pipeline.

There are two independent collection paths, each with its own time budget,
because they have very different workloads:
  - run_arxiv_collection(): a fixed number of papers per year was requested
    (sample_size_per_year). Hard time-boxed to comfortably finish within a
    5-minute budget (SAMPLE_DEADLINE_SECONDS).
  - run_arxiv_collection_all(): no sample size was requested, i.e. "collect
    everything" for the category/year range. This has to page much further
    into each year's results, so it gets its own 8-minute budget
    (ALL_DEADLINE_SECONDS) and its own worker rather than sharing the sampled
    path's tighter deadline.

Both paths share four safeguards:
  1. Per-year budgeting: each year in the requested range gets its own slice
     of the time and result-count budget, queried independently. Querying the
     whole multi-year range in one descending-date pass would keep paging
     through the newest year (e.g. only December of the end year) until the
     deadline hit, silently starving every earlier year in a range with many
     matches.
  2. Per-quarter budgeting within each year, for the same reason one level
     down: arXiv only returns results newest-first, so a single per-year
     query for a high-volume category (e.g. cs.LG) exhausts its result cap
     within the first few months and never reaches back through the rest of
     the year. Splitting each year's cap evenly across its four quarters and
     querying them independently keeps the candidate pool spread across the
     whole year regardless of how prolific the category is.
  3. A soft deadline checked between fetched results, so a normally-streaming
     query stops promptly once its per-quarter budget has elapsed.
  4. A hard watchdog (thread.join(timeout=...)) around the whole fetch, so
     that even if the underlying HTTP call itself hangs (arXiv unreachable,
     network stall -- requests has no default timeout, so a soft check
     between results never gets a chance to run in that case) we still give
     up and report back with whatever was collected, instead of leaving the
     dataset stuck in "collecting" forever.

Sample size (in run_arxiv_collection) is interpreted per year, not as a
total: arXiv only lets us page results sorted by submittedDate, so for each
quarter we over-fetch a candidate pool (newest-first, since that's the only
ordering the API offers) and then draw a *random* subset of that pool down to
the requested per-year size. That avoids two biases a naive "take the first
N" would introduce: (1) skewing toward papers submitted late in the year, and
(2) leaving the final dataset sorted by date, which real-world datasets
aren't. run_arxiv_collection_all skips this sampling step entirely -- it
keeps every (deduplicated) result it fetches, since the point is to collect
everything.
"""

import calendar
import logging
import threading
import time

import arxiv
import pandas as pd
import requests

logger = logging.getLogger("ml-service.arxiv_jobs")

PAGE_SIZE = 2000              # arXiv API's max page size; large pages minimize the number of
                               # DELAY_SECONDS waits needed to fill a candidate pool, so the
                               # time budget covers the whole year instead of only the newest
                               # few pages (which -- since results come back newest-first --
                               # would otherwise leave every candidate pool from the tail end
                               # of the year, e.g. December only)
DELAY_SECONDS = 3.0           # arXiv API asks for >=3s between page requests
NUM_RETRIES = 2
QUARTERS = [(1, 3), (4, 6), (7, 9), (10, 12)]  # (start_month, end_month) per calendar quarter

# --- sample_size_per_year path -----------------------------------------------
SAMPLE_DEADLINE_SECONDS = 280  # hard fetch cutoff; leaves headroom under the 5-minute budget
MAX_PER_YEAR_CAP = 20000       # constant cap on papers fetched (and sampled down to) per year
OVERSAMPLE_FACTOR = 3          # how large a candidate pool to fetch before randomly sampling down

# --- "collect everything" path -----------------------------------------------
ALL_DEADLINE_SECONDS = 450     # hard fetch cutoff; leaves headroom under the 8-minute budget
ALL_QUARTER_CAP = 10000        # safety ceiling per quarter (5 pages); the real limiter in
                                # practice is the query naturally running out of matches, or
                                # the time budget, not this cap


def _build_query(category: str, from_dt: str, until_dt: str) -> str:
    return f"cat:{category} AND submittedDate:[{from_dt} TO {until_dt}]"


def _quarter_bounds(year: int, start_month: int, end_month: int) -> tuple[str, str]:
    last_day = calendar.monthrange(year, end_month)[1]
    return f"{year}{start_month:02d}010000", f"{year}{end_month:02d}{last_day:02d}2359"


def _split_evenly(total: int, parts: int) -> list[int]:
    """Splits `total` into `parts` near-equal ints (remainder to the first few)."""
    base, remainder = divmod(total, parts)
    return [base + 1 if i < remainder else base for i in range(parts)]


def _result_to_row(result) -> dict:
    return {
        "Title": result.title.replace("\n", " ").strip(),
        "Abstract": result.summary.replace("\n", " ").strip(),
        "Authors": ", ".join(a.name for a in result.authors),
        "Published_Date": result.published.strftime("%Y-%m-%d"),
        "Year": result.published.year,
        "Category": result.primary_category,
        "URL": result.entry_id,
    }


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


# ============================================================================
# sample_size_per_year path
# ============================================================================

def _fetch_worker(category: str, start_year: int, end_year: int, per_year_cap: int, deadline_seconds: float, year_records: dict, errors: list):
    """Runs on its own thread so the caller can enforce a hard wall-clock
    timeout via Thread.join() even if a network call inside here blocks.

    Queries each year in the range separately, and each year's quarters
    separately in turn, rather than one query sorted by submittedDate across
    the whole range -- see the module docstring for why. Each level gets its
    own slice of the time and result-count budget, collecting into
    year_records[year] so the caller can randomly sample within each year
    afterward.
    """
    try:
        client = arxiv.Client(page_size=PAGE_SIZE, delay_seconds=DELAY_SECONDS, num_retries=NUM_RETRIES)
        years = list(range(start_year, end_year + 1))
        per_year_budget = deadline_seconds / len(years)
        per_quarter_budget = per_year_budget / len(QUARTERS)
        overall_deadline = time.time() + deadline_seconds
        quarter_caps = _split_evenly(per_year_cap, len(QUARTERS))

        for year in years:
            if time.time() > overall_deadline:
                break
            year_deadline = time.time() + per_year_budget
            bucket = year_records.setdefault(year, [])

            for (start_month, end_month), quarter_cap in zip(QUARTERS, quarter_caps):
                if quarter_cap <= 0 or time.time() > year_deadline or time.time() > overall_deadline:
                    break
                quarter_deadline = time.time() + per_quarter_budget
                from_dt, until_dt = _quarter_bounds(year, start_month, end_month)
                search = arxiv.Search(
                    query=_build_query(category, from_dt, until_dt),
                    max_results=quarter_cap,
                    sort_by=arxiv.SortCriterion.SubmittedDate,
                    sort_order=arxiv.SortOrder.Descending,
                )
                quarter_count = 0
                for result in client.results(search):
                    bucket.append(_result_to_row(result))
                    quarter_count += 1
                    if quarter_count >= quarter_cap or time.time() > quarter_deadline or time.time() > overall_deadline:
                        break
    except Exception as exc:  # noqa: BLE001 - reported to the joining thread, not raised
        errors.append(str(exc))


def run_arxiv_collection(
    dataset_id: int,
    category: str,
    start_year: int,
    end_year: int,
    sample_size_per_year: int,
    callback_url: str,
    callback_token: str,
):
    """Collects a per-year random sample of papers. sample_size_per_year is
    required here -- the "no sample size, collect everything" case is handled
    entirely separately by run_arxiv_collection_all, which has its own
    (larger) time budget and skips the random-sampling step below."""
    year_records: dict[int, list[dict]] = {}
    errors: list[str] = []

    # Target is capped per year regardless of what was requested, so a huge
    # request can't blow the time budget or return an unreasonably large file.
    target_per_year = min(sample_size_per_year, MAX_PER_YEAR_CAP)
    per_year_cap = min(target_per_year * OVERSAMPLE_FACTOR, MAX_PER_YEAR_CAP)

    worker = threading.Thread(
        target=_fetch_worker,
        args=(category, start_year, end_year, per_year_cap, SAMPLE_DEADLINE_SECONDS, year_records, errors),
        daemon=True,
    )
    worker.start()
    worker.join(timeout=SAMPLE_DEADLINE_SECONDS + 20)  # grace period beyond the worker's own soft deadline
    timed_out = worker.is_alive()
    if timed_out:
        logger.warning("arXiv fetch for dataset %s did not finish in time; using partial results", dataset_id)

    try:
        capped = timed_out
        year_frames = []
        for year, rows in year_records.items():
            if not rows:
                continue
            df_year = pd.DataFrame(rows).drop_duplicates(subset=["Title"])
            if len(df_year) > target_per_year:
                df_year = df_year.sample(n=target_per_year)
            elif len(df_year) < target_per_year:
                capped = True  # arXiv didn't have enough papers that year to fill the request
            if target_per_year < sample_size_per_year:
                capped = True  # requested more than the per-year cap allows
            year_frames.append(df_year)

        if not year_frames:
            message = errors[0] if errors else (
                "arXiv did not respond in time." if timed_out
                else "No papers were found for the selected category and year range."
            )
            _post_callback(callback_url, callback_token, {
                "dataset_id": dataset_id, "status": "failed", "error_message": message,
            })
            return

        # Concatenating per-year (already-random) frames still leaves the file
        # grouped year-by-year, so shuffle the whole thing to remove any date
        # ordering before it's saved.
        df = pd.concat(year_frames, ignore_index=True).drop_duplicates(subset=["Title"])
        df = df.sample(frac=1).reset_index(drop=True)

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


# ============================================================================
# "collect everything" path (no sample_size_per_year given)
# ============================================================================

def _fetch_worker_all(category: str, start_year: int, end_year: int, deadline_seconds: float, year_records: dict, errors: list):
    """Same per-year/per-quarter budgeting as _fetch_worker, but queries with
    a large per-quarter cap (ALL_QUARTER_CAP) instead of a user-requested
    sample size, since the goal here is to collect as much of the year as the
    time budget allows rather than a fixed-size random subset."""
    try:
        client = arxiv.Client(page_size=PAGE_SIZE, delay_seconds=DELAY_SECONDS, num_retries=NUM_RETRIES)
        years = list(range(start_year, end_year + 1))
        per_year_budget = deadline_seconds / len(years)
        per_quarter_budget = per_year_budget / len(QUARTERS)
        overall_deadline = time.time() + deadline_seconds

        for year in years:
            if time.time() > overall_deadline:
                break
            year_deadline = time.time() + per_year_budget
            bucket = year_records.setdefault(year, [])

            for start_month, end_month in QUARTERS:
                if time.time() > year_deadline or time.time() > overall_deadline:
                    break
                quarter_deadline = time.time() + per_quarter_budget
                from_dt, until_dt = _quarter_bounds(year, start_month, end_month)
                search = arxiv.Search(
                    query=_build_query(category, from_dt, until_dt),
                    max_results=ALL_QUARTER_CAP,
                    sort_by=arxiv.SortCriterion.SubmittedDate,
                    sort_order=arxiv.SortOrder.Descending,
                )
                quarter_count = 0
                for result in client.results(search):
                    bucket.append(_result_to_row(result))
                    quarter_count += 1
                    if quarter_count >= ALL_QUARTER_CAP or time.time() > quarter_deadline or time.time() > overall_deadline:
                        break
    except Exception as exc:  # noqa: BLE001 - reported to the joining thread, not raised
        errors.append(str(exc))


def run_arxiv_collection_all(
    dataset_id: int,
    category: str,
    start_year: int,
    end_year: int,
    callback_url: str,
    callback_token: str,
):
    """Collects every paper (no per-year sample size) for the category/year
    range, hard time-boxed to ALL_DEADLINE_SECONDS (8-minute budget). Kept
    entirely separate from run_arxiv_collection so the sample-size path's
    behavior and budget are unaffected."""
    year_records: dict[int, list[dict]] = {}
    errors: list[str] = []

    worker = threading.Thread(
        target=_fetch_worker_all,
        args=(category, start_year, end_year, ALL_DEADLINE_SECONDS, year_records, errors),
        daemon=True,
    )
    worker.start()
    worker.join(timeout=ALL_DEADLINE_SECONDS + 20)  # grace period beyond the worker's own soft deadline
    timed_out = worker.is_alive()
    if timed_out:
        logger.warning("arXiv fetch for dataset %s did not finish in time; using partial results", dataset_id)

    try:
        capped = timed_out
        year_frames = []
        for year, rows in year_records.items():
            if not rows:
                continue
            df_year = pd.DataFrame(rows).drop_duplicates(subset=["Title"])
            if len(df_year) >= ALL_QUARTER_CAP * len(QUARTERS):
                capped = True  # hit the per-year safety ceiling before exhausting arXiv's matches
            year_frames.append(df_year)

        if not year_frames:
            message = errors[0] if errors else (
                "arXiv did not respond in time." if timed_out
                else "No papers were found for the selected category and year range."
            )
            _post_callback(callback_url, callback_token, {
                "dataset_id": dataset_id, "status": "failed", "error_message": message,
            })
            return

        df = pd.concat(year_frames, ignore_index=True).drop_duplicates(subset=["Title"])
        df = df.sample(frac=1).reset_index(drop=True)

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
    """Dispatches to the sampled or "collect everything" pipeline depending on
    whether sample_size_per_year was given, each on its own background thread
    with its own time budget (see module docstring)."""
    if kwargs.get("sample_size_per_year"):
        target = run_arxiv_collection
    else:
        kwargs = {k: v for k, v in kwargs.items() if k != "sample_size_per_year"}
        target = run_arxiv_collection_all
    thread = threading.Thread(target=target, kwargs=kwargs, daemon=True)
    thread.start()
