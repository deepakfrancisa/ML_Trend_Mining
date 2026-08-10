from django.db import models

from datasets.models import Dataset


class Analysis(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    class Stage(models.TextChoices):
        DATASET_UPLOADED = "dataset_uploaded", "Dataset Uploaded"
        PREPROCESSING = "preprocessing", "Preprocessing"
        EMBEDDING = "embedding", "Embedding Generation"
        TOPIC_MODELING = "topic_modeling", "BERTopic Analysis"
        TOPIC_EXTRACTION = "topic_extraction", "Topic Extraction"
        TREND_ANALYSIS = "trend_analysis", "Trend Analysis"
        EXPLAINABLE_AI = "explainable_ai", "Explainable AI"
        SUMMARY_GENERATION = "summary_generation", "Summary Generation"
        DONE = "done", "Done"

    code = models.CharField(max_length=32, unique=True, blank=True)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="analyses")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.QUEUED)
    stage = models.CharField(max_length=32, choices=Stage.choices, default=Stage.DATASET_UPLOADED)
    error_message = models.TextField(blank=True, null=True)

    total_topics = models.IntegerField(default=0)
    total_documents = models.IntegerField(default=0)
    outlier_count = models.IntegerField(default=0)
    year_min = models.IntegerField(null=True, blank=True)
    year_max = models.IntegerField(null=True, blank=True)
    preprocessing_samples = models.JSONField(default=list, blank=True)

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Analyses"
        indexes = [
            models.Index(fields=["dataset", "-created_at"]),
            models.Index(fields=["status"]),
        ]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.code:
            self.code = f"ANL-{self.created_at.year}-{self.pk:05d}"
            super().save(update_fields=["code"])

    def __str__(self):
        return self.code

    @property
    def owner(self):
        return self.dataset.user


class Topic(models.Model):
    class TrendClassification(models.TextChoices):
        EMERGING = "emerging", "Emerging"
        STABLE = "stable", "Stable"
        DECLINING = "declining", "Declining"
        UNKNOWN = "unknown", "Unknown"

    class CoverageClassification(models.TextChoices):
        MOST_COVERED = "most_covered", "Most Covered"
        MODERATE = "moderate", "Moderate"
        LESS_COVERED = "less_covered", "Less Covered"

    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name="topics")
    topic_id = models.IntegerField()  # BERTopic's numeric topic id (-1 = outlier)
    topic_name = models.CharField(max_length=500)
    document_count = models.IntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    representative_docs = models.JSONField(default=list, blank=True)  # [{"title":..., "year":...}]
    trend_classification = models.CharField(
        max_length=16, choices=TrendClassification.choices, default=TrendClassification.UNKNOWN
    )
    coverage_classification = models.CharField(
        max_length=16, choices=CoverageClassification.choices, default=CoverageClassification.MODERATE
    )
    growth = models.FloatField(default=0.0)
    first_year = models.IntegerField(null=True, blank=True)
    last_year = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-document_count"]
        unique_together = [["analysis", "topic_id"]]
        indexes = [
            models.Index(fields=["analysis", "topic_id"]),
            models.Index(fields=["trend_classification"]),
            models.Index(fields=["coverage_classification"]),
        ]

    def __str__(self):
        return f"{self.topic_name} ({self.analysis.code})"


class TopicKeyword(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="keywords")
    keyword = models.CharField(max_length=255)
    weight = models.FloatField(default=0.0)

    class Meta:
        ordering = ["-weight"]
        indexes = [models.Index(fields=["topic"])]


class TopicTrend(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="trend_points")
    year = models.IntegerField()
    document_count = models.IntegerField(default=0)
    percentage = models.FloatField(default=0.0)

    class Meta:
        ordering = ["year"]
        unique_together = [["topic", "year"]]
        indexes = [models.Index(fields=["topic", "year"])]


class TopicRelationship(models.Model):
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name="relationships")
    topic_a = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="relationships_as_a")
    topic_b = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="relationships_as_b")
    similarity = models.FloatField(default=0.0)

    class Meta:
        unique_together = [["topic_a", "topic_b"]]
        indexes = [models.Index(fields=["analysis"])]


class ResearchGap(models.Model):
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name="research_gaps")
    topic_a = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="gaps_as_a")
    topic_b = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="gaps_as_b", null=True, blank=True)
    overlap_level = models.CharField(max_length=20, default="Low")
    recent_trend = models.CharField(max_length=20, default="Increasing")
    potential_direction = models.TextField()
    evidence = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["analysis"])]


class ResearchSuggestion(models.Model):
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name="suggestions")
    title = models.CharField(max_length=500)
    description = models.TextField()
    evidence = models.JSONField(default=dict, blank=True)
    supporting_topics = models.JSONField(default=list, blank=True)  # [topic_name, ...]
    keywords = models.JSONField(default=list, blank=True)
    research_question = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["analysis"])]


class Summary(models.Model):
    analysis = models.OneToOneField(Analysis, on_delete=models.CASCADE, related_name="summary")
    dataset_overview = models.JSONField(default=dict, blank=True)
    major_findings = models.JSONField(default=dict, blank=True)
    topic_insights = models.JSONField(default=dict, blank=True)
    explainability_insights = models.JSONField(default=dict, blank=True)
    research_opportunities = models.JSONField(default=list, blank=True)
    recommended_directions = models.JSONField(default=list, blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)


class ChatMessage(models.Model):
    """AI Assistant conversation history, scoped to one analysis."""

    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name="chat_messages")
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField()
    is_dataset_derived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["analysis", "created_at"])]
