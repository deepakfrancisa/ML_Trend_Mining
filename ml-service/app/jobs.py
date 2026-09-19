"""
Background job orchestration for the analysis pipeline. No Celery/Redis —
runs each analysis in a background thread and reports stage/status via an
in-memory store (polled by Django) plus a completion callback (pushed to
Django's internal webhook). Good enough for a single-instance local deployment.
"""

import logging
import threading
import time
import traceback

import pandas as pd
import requests

from .pipeline import analysis_builder, preprocessing, topic_modeling, trend_analysis
from .state import EXPLAIN_CACHE, JOB_STORE

logger = logging.getLogger("ml-service.jobs")


def _set_stage(analysis_id: int, stage: str, status: str = "processing", error: str | None = None):
    JOB_STORE[analysis_id] = {
        "status": status,
        "stage": stage,
        "error": error,
        "updated_at": time.time(),
    }


def run_pipeline(
    analysis_id: int,
    dataset_path: str,
    title_column: str | None,
    abstract_column: str | None,
    year_column: str | None,
    callback_url: str,
    callback_token: str,
    nr_topics: int | str = "auto",
):
    try:
        _set_stage(analysis_id, "preprocessing")
        raw_df = pd.read_csv(dataset_path, low_memory=False)
        clean_df = preprocessing.load_and_clean(raw_df, title_column, abstract_column, year_column)

        if len(clean_df) < 20:
            raise ValueError(
                f"Only {len(clean_df)} usable records after cleaning — need at least 20 for topic modeling."
            )

        preprocessing_samples = [
            {
                "original": str(row["Abstract"])[:400],
                "processed": str(row["clean_text"])[:400],
            }
            for _, row in clean_df.head(3).iterrows()
        ]

        _set_stage(analysis_id, "embedding")
        _set_stage(analysis_id, "topic_modeling")
        result_df, topic_model, embeddings, _sbert = topic_modeling.run_topic_modeling(clean_df, nr_topics=nr_topics)

        _set_stage(analysis_id, "topic_extraction")
        _set_stage(analysis_id, "trend_analysis")
        trend_rep = trend_analysis.trend_report(result_df, top_n=15)

        topics_out = analysis_builder.build_topics(result_df, topic_model, trend_rep, embeddings)
        relationships = analysis_builder.build_relationships(result_df, embeddings, topics_out)
        research_gaps = analysis_builder.build_research_gaps(topics_out, relationships)
        suggestions = analysis_builder.build_suggestions(topics_out, research_gaps)

        _set_stage(analysis_id, "explainable_ai")
        explainability, clf, vectorizer, classifier_accuracy = analysis_builder.build_explainability_insights(result_df, topics_out)

        _set_stage(analysis_id, "summary_generation")
        summary = analysis_builder.build_summary_content(
            topics_out, relationships, research_gaps, suggestions, explainability, classifier_accuracy
        )
        # cache the already-trained classifier for on-demand per-document explanation requests later
        EXPLAIN_CACHE[analysis_id] = {"df": result_df, "clf": clf, "vectorizer": vectorizer}

        year_series = result_df["Year"].dropna()
        payload = {
            "analysis_id": analysis_id,
            "status": "completed",
            "total_documents": int(len(result_df)),
            "outlier_count": int((result_df["Topic"] == -1).sum()),
            "year_min": int(year_series.min()) if len(year_series) else None,
            "year_max": int(year_series.max()) if len(year_series) else None,
            "topics": topics_out,
            "relationships": relationships,
            "research_gaps": research_gaps,
            "suggestions": suggestions,
            "summary": summary,
            "preprocessing_samples": preprocessing_samples,
            "topic_classifier_accuracy": classifier_accuracy,
        }

        _set_stage(analysis_id, "done", status="completed")
        _post_callback(callback_url, callback_token, payload)

    except Exception as exc:
        logger.exception("Pipeline failed for analysis %s", analysis_id)
        _set_stage(analysis_id, "failed", status="failed", error=str(exc))
        _post_callback(callback_url, callback_token, {
            "analysis_id": analysis_id,
            "status": "failed",
            "error_message": f"{exc}",
            "traceback": traceback.format_exc(),
        })


def _post_callback(callback_url: str, token: str, payload: dict):
    try:
        requests.post(
            callback_url,
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
    except requests.RequestException:
        logger.exception("Failed to POST callback to Django for analysis %s", payload.get("analysis_id"))


def start_pipeline_async(**kwargs):
    thread = threading.Thread(target=run_pipeline, kwargs=kwargs, daemon=True)
    thread.start()
