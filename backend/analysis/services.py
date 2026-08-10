import logging

import requests
from django.conf import settings
from django.utils import timezone

from .models import (
    Analysis, ResearchGap, ResearchSuggestion, Summary, Topic, TopicKeyword,
    TopicRelationship, TopicTrend,
)

logger = logging.getLogger("analysis.services")


def start_ml_processing(analysis: Analysis):
    """Fires the async job on the FastAPI ml-service. Non-blocking: the ml-service
    responds immediately (202) and reports back via the internal callback."""
    dataset = analysis.dataset
    callback_url = f"{settings.DJANGO_BASE_URL}/api/internal/analysis/{analysis.id}/callback/"

    analysis.status = Analysis.Status.PROCESSING
    analysis.stage = Analysis.Stage.PREPROCESSING
    analysis.started_at = timezone.now()
    analysis.save(update_fields=["status", "stage", "started_at"])

    try:
        requests.post(
            f"{settings.ML_SERVICE_URL}/process",
            json={
                "analysis_id": analysis.id,
                "dataset_path": dataset.file.path,
                "title_column": dataset.title_column,
                "abstract_column": dataset.abstract_column,
                "year_column": dataset.year_column,
                "callback_url": callback_url,
                "callback_token": settings.ML_SERVICE_CALLBACK_TOKEN,
            },
            timeout=10,
        )
    except requests.RequestException as exc:
        logger.exception("Could not reach ml-service for analysis %s", analysis.id)
        analysis.status = Analysis.Status.FAILED
        analysis.stage = Analysis.Stage.PREPROCESSING
        analysis.error_message = f"ML service unavailable: {exc}"
        analysis.completed_at = timezone.now()
        analysis.save(update_fields=["status", "stage", "error_message", "completed_at"])


def persist_results(analysis: Analysis, payload: dict):
    """Called by the internal callback view once the ml-service finishes.
    Persists the full structured results into Topic/TopicKeyword/TopicTrend/
    TopicRelationship/ResearchGap/ResearchSuggestion/Summary rows."""

    if payload.get("status") == "failed":
        analysis.status = Analysis.Status.FAILED
        analysis.stage = Analysis.Stage.PREPROCESSING
        analysis.error_message = payload.get("error_message", "Analysis failed.")
        analysis.completed_at = timezone.now()
        analysis.save(update_fields=["status", "stage", "error_message", "completed_at"])
        return

    analysis.total_documents = payload.get("total_documents", 0)
    analysis.outlier_count = payload.get("outlier_count", 0)
    analysis.year_min = payload.get("year_min")
    analysis.year_max = payload.get("year_max")
    analysis.preprocessing_samples = payload.get("preprocessing_samples", [])

    topic_map = {}
    for t in payload.get("topics", []):
        topic = Topic.objects.create(
            analysis=analysis,
            topic_id=t["topic_id"],
            topic_name=t["topic_name"],
            document_count=t["document_count"],
            percentage=t["percentage"],
            representative_docs=t.get("representative_docs", []),
            trend_classification=t.get("trend_classification", "unknown"),
            coverage_classification=t.get("coverage_classification", "moderate"),
            growth=t.get("growth", 0.0),
            first_year=t.get("first_year"),
            last_year=t.get("last_year"),
        )
        topic_map[t["topic_id"]] = topic

        TopicKeyword.objects.bulk_create([
            TopicKeyword(topic=topic, keyword=k["keyword"], weight=k["weight"])
            for k in t.get("keywords", [])
        ])
        TopicTrend.objects.bulk_create([
            TopicTrend(
                topic=topic, year=p["year"],
                document_count=p["document_count"], percentage=p.get("percentage", 0.0),
            )
            for p in t.get("trend_points", [])
        ])

    analysis.total_topics = len(topic_map)

    for r in payload.get("relationships", []):
        topic_a = topic_map.get(r["topic_id_a"])
        topic_b = topic_map.get(r["topic_id_b"])
        if not topic_a or not topic_b:
            continue
        if topic_a.pk > topic_b.pk:
            topic_a, topic_b = topic_b, topic_a
        TopicRelationship.objects.get_or_create(
            analysis=analysis, topic_a=topic_a, topic_b=topic_b,
            defaults={"similarity": r["similarity"]},
        )

    for g in payload.get("research_gaps", []):
        topic_a = topic_map.get(g["topic_id_a"])
        topic_b = topic_map.get(g.get("topic_id_b"))
        if not topic_a:
            continue
        ResearchGap.objects.create(
            analysis=analysis, topic_a=topic_a, topic_b=topic_b,
            overlap_level=g.get("overlap_level", "Low"),
            recent_trend=g.get("recent_trend", "Increasing"),
            potential_direction=g.get("potential_direction", ""),
            evidence=g.get("evidence", {}),
        )

    for s in payload.get("suggestions", []):
        ResearchSuggestion.objects.create(
            analysis=analysis,
            title=s.get("title", ""),
            description=s.get("description", ""),
            evidence=s.get("evidence", {}),
            supporting_topics=s.get("supporting_topics", []),
            keywords=s.get("keywords", []),
            research_question=s.get("research_question", ""),
        )

    dataset = analysis.dataset
    summary_payload = payload.get("summary", {})
    Summary.objects.update_or_create(
        analysis=analysis,
        defaults={
            "dataset_overview": {
                "filename": dataset.filename,
                "total_records": dataset.total_records,
                "valid_records": dataset.valid_records,
                "duplicate_records": dataset.duplicate_records,
                "missing_abstracts": dataset.missing_abstracts,
                "missing_years": dataset.missing_years,
                "year_range": (
                    f"{analysis.year_min}-{analysis.year_max}"
                    if analysis.year_min and analysis.year_max else "N/A"
                ),
            },
            "major_findings": summary_payload.get("major_findings", {}),
            "topic_insights": summary_payload.get("topic_insights", {}),
            "explainability_insights": summary_payload.get("explainability_insights", {}),
            "research_opportunities": summary_payload.get("research_opportunities", []),
            "recommended_directions": summary_payload.get("recommended_directions", []),
        },
    )

    analysis.status = Analysis.Status.COMPLETED
    analysis.stage = Analysis.Stage.DONE
    analysis.completed_at = timezone.now()
    analysis.save()
