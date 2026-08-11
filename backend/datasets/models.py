import os
import uuid

from django.conf import settings
from django.db import models


def dataset_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1] or ".csv"
    return f"datasets/{instance.user_id}/{uuid.uuid4().hex}{ext}"


class Dataset(models.Model):
    class ValidationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        NEEDS_MAPPING = "needs_mapping", "Needs Column Mapping"
        VALID = "valid", "Valid"
        INVALID = "invalid", "Invalid"

    class Source(models.TextChoices):
        UPLOAD = "upload", "Uploaded File"
        ARXIV = "arxiv", "arXiv Collection"

    class CollectionStatus(models.TextChoices):
        QUEUED = "queued", "Queued"
        COLLECTING = "collecting", "Collecting"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="datasets")
    filename = models.CharField(max_length=255)
    file = models.FileField(upload_to=dataset_upload_path, max_length=500, blank=True)
    file_size = models.BigIntegerField(default=0)

    # Where the dataset came from (section: two dataset-acquisition options)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.UPLOAD)
    collection_status = models.CharField(
        max_length=16, choices=CollectionStatus.choices, default=CollectionStatus.COMPLETED
    )
    collection_progress = models.JSONField(default=dict, blank=True)
    collection_error = models.TextField(blank=True, null=True)

    # arXiv collection parameters (only set when source == arxiv)
    arxiv_category = models.CharField(max_length=32, blank=True, null=True)
    arxiv_start_year = models.IntegerField(blank=True, null=True)
    arxiv_end_year = models.IntegerField(blank=True, null=True)
    arxiv_sample_size_per_year = models.IntegerField(blank=True, null=True)

    # Column mapping (auto-detected or user-supplied)
    title_column = models.CharField(max_length=255, blank=True, null=True)
    abstract_column = models.CharField(max_length=255, blank=True, null=True)
    year_column = models.CharField(max_length=255, blank=True, null=True)
    author_column = models.CharField(max_length=255, blank=True, null=True)
    category_column = models.CharField(max_length=255, blank=True, null=True)
    available_columns = models.JSONField(default=list, blank=True)

    # Validation report (section 7)
    total_records = models.IntegerField(default=0)
    duplicate_records = models.IntegerField(default=0)
    missing_abstracts = models.IntegerField(default=0)
    missing_titles = models.IntegerField(default=0)
    missing_years = models.IntegerField(default=0)
    valid_records = models.IntegerField(default=0)
    encoding_used = models.CharField(max_length=32, blank=True, null=True)

    validation_status = models.CharField(
        max_length=20, choices=ValidationStatus.choices, default=ValidationStatus.PENDING
    )
    validation_errors = models.JSONField(default=list, blank=True)

    is_demo = models.BooleanField(default=False)
    upload_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-upload_date"]
        indexes = [
            models.Index(fields=["user", "-upload_date"]),
            models.Index(fields=["validation_status"]),
        ]

    def __str__(self):
        return f"{self.filename} ({self.user.email})"
