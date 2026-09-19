"""
Registers the repo's pre-built ArXiv cs.LG dataset + fitted BERTopic model
(data/arxiv_threeyear.csv, outputs/bertopic_model, outputs/embeddings.npy,
data/topics_dataset.csv) as a demo dataset with a fully computed analysis, so
there's an immediately viewable full analysis without waiting ~20+ minutes for
BERTopic to refit. Reuses the same ml-service pipeline/analysis_builder code
that a real upload would go through — this just skips embedding/clustering by
loading the already-fitted artifacts.

Usage: python manage.py seed_demo_dataset
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from analysis.models import Analysis
from analysis.services import persist_results
from datasets.models import Dataset
from datasets.validation import build_validation_report, detect_columns, read_csv_any_encoding

REPO_ROOT = Path(settings.BASE_DIR).parent
ML_SERVICE_DIR = REPO_ROOT / "ml-service"
DATA_DIR = REPO_ROOT / "data"
OUTPUTS_DIR = REPO_ROOT / "outputs"

DEMO_EMAIL = "demo@research-mining.local"
DEMO_PASSWORD = "DemoResearch2026!"


class Command(BaseCommand):
    help = "Seed a demo user + pre-computed BERTopic analysis from the repo's existing artifacts."

    def handle(self, *args, **options):
        raw_csv = DATA_DIR / "arxiv_threeyear.csv"
        topics_csv = DATA_DIR / "topics_dataset.csv"
        model_dir = OUTPUTS_DIR / "bertopic_model"
        embeddings_path = OUTPUTS_DIR / "embeddings.npy"

        for path in [raw_csv, topics_csv, model_dir, embeddings_path]:
            if not path.exists():
                self.stderr.write(self.style.ERROR(f"Missing expected artifact: {path}"))
                return

        sys.path.insert(0, str(ML_SERVICE_DIR))
        from bertopic import BERTopic  # noqa: E402
        from app.pipeline import trend_analysis  # noqa: E402
        from app.pipeline.analysis_builder import (  # noqa: E402
            build_explainability_insights, build_relationships, build_research_gaps,
            build_summary_content, build_suggestions, build_topics,
        )

        user, created = User.objects.get_or_create(
            email=DEMO_EMAIL,
            defaults=dict(
                username=DEMO_EMAIL, name="Demo Researcher", designation=User.Designation.SCHOLAR,
                institution="Research Mining Demo", role=User.Role.USER,
            ),
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
            self.stdout.write(self.style.SUCCESS(f"Created demo user {DEMO_EMAIL} / {DEMO_PASSWORD}"))
        else:
            self.stdout.write(f"Demo user already exists: {DEMO_EMAIL}")

        if Dataset.objects.filter(user=user, is_demo=True).exists():
            self.stdout.write(self.style.WARNING("Demo dataset already registered — skipping."))
            return

        self.stdout.write("Validating raw dataset...")
        raw_df, encoding = read_csv_any_encoding(raw_csv)
        mapping = detect_columns(raw_df.columns)
        report = build_validation_report(raw_df, mapping)

        with transaction.atomic():
            dataset = Dataset(
                user=user, filename="arxiv_threeyear.csv (demo)", file_size=raw_csv.stat().st_size,
                encoding_used=encoding, available_columns=list(raw_df.columns), is_demo=True,
                **mapping,
            )
            with open(raw_csv, "rb") as f:
                dataset.file.save("arxiv_threeyear_demo.csv", File(f), save=False)
            dataset.total_records = report["total_records"]
            dataset.duplicate_records = report["duplicate_records"]
            dataset.missing_abstracts = report["missing_abstracts"]
            dataset.missing_titles = report["missing_titles"]
            dataset.missing_years = report["missing_years"]
            dataset.valid_records = report["valid_records"]
            dataset.validation_errors = report["errors"]
            dataset.validation_status = Dataset.ValidationStatus.VALID
            dataset.save()

            analysis = Analysis.objects.create(dataset=dataset, status=Analysis.Status.PROCESSING)

        self.stdout.write("Loading fitted BERTopic model + embeddings (this may take a minute)...")
        topic_model = BERTopic.load(str(model_dir))
        embeddings = np.load(embeddings_path)
        result_df = pd.read_csv(topics_csv, low_memory=False)
        result_df["Topic"] = result_df["Topic"].astype(int)
        result_df["Year"] = pd.to_numeric(result_df["Year"], errors="coerce")

        self.stdout.write("Computing trend report...")
        trend_rep = trend_analysis.trend_report(result_df, top_n=15)

        self.stdout.write("Building topics/relationships/gaps/suggestions...")
        topics_out = build_topics(result_df, topic_model, trend_rep, embeddings)
        relationships = build_relationships(result_df, embeddings, topics_out)
        research_gaps = build_research_gaps(topics_out, relationships)
        suggestions = build_suggestions(topics_out, research_gaps)

        self.stdout.write("Computing explainability insights (training TF-IDF+LogReg classifier)...")
        explainability, _clf, _vectorizer, classifier_accuracy = build_explainability_insights(result_df, topics_out)
        if classifier_accuracy is not None:
            self.stdout.write(f"Surrogate classifier accuracy on held-out split: {classifier_accuracy:.4f}")

        summary = build_summary_content(
            topics_out, relationships, research_gaps, suggestions, explainability, classifier_accuracy
        )
        preprocessing_samples = [
            {"original": str(row["Abstract"])[:400], "processed": str(row["clean_text"])[:400]}
            for _, row in result_df.head(3).iterrows()
        ]

        year_series = result_df["Year"].dropna()
        payload = {
            "analysis_id": analysis.id,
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

        self.stdout.write("Persisting results...")
        persist_results(analysis, payload)

        self.stdout.write(self.style.SUCCESS(
            f"Demo dataset + analysis ready. Login: {DEMO_EMAIL} / {DEMO_PASSWORD} "
            f"(analysis {analysis.code}, {analysis.total_topics} topics, {analysis.total_documents} papers)."
        ))
