"""
Dispatches arXiv paper collection to the FastAPI ml-service, which does the
actual fetching on a background thread (time-boxed to 5 minutes when a
sample_size_per_year is given, or 8 minutes when collecting every paper in
the range) and reports the result back via the internal callback -- same
non-blocking dispatch pattern as analysis/services.py:start_ml_processing.
"""

import logging

import requests
from django.conf import settings
from django.utils import timezone

from .models import Dataset

logger = logging.getLogger("datasets.arxiv_service")


def start_arxiv_collection(dataset: Dataset):
    callback_url = f"{settings.DJANGO_BASE_URL}/api/internal/datasets/arxiv/{dataset.id}/callback/"

    dataset.collection_status = Dataset.CollectionStatus.COLLECTING
    dataset.save(update_fields=["collection_status"])

    try:
        resp = requests.post(
            f"{settings.ML_SERVICE_URL}/arxiv/collect",
            json={
                "dataset_id": dataset.id,
                "category": dataset.arxiv_category,
                "start_year": dataset.arxiv_start_year,
                "end_year": dataset.arxiv_end_year,
                "sample_size_per_year": dataset.arxiv_sample_size_per_year,
                "callback_url": callback_url,
                "callback_token": settings.ML_SERVICE_CALLBACK_TOKEN,
            },
            timeout=10,
        )
        # requests.post() only raises on connection-level failures, not on HTTP
        # error statuses -- without this check a 404/422/500 response from the
        # ml-service would silently leave the dataset stuck in "collecting"
        # forever, since no job ever actually starts to call back.
        if not resp.ok:
            raise requests.HTTPError(f"ml-service returned {resp.status_code}: {resp.text[:300]}")
    except requests.RequestException as exc:
        logger.exception("Could not start arXiv collection on ml-service (dataset %s)", dataset.id)
        dataset.collection_status = Dataset.CollectionStatus.FAILED
        dataset.collection_error = f"ML service unavailable: {exc}"
        dataset.save(update_fields=["collection_status", "collection_error"])
