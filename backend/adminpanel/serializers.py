from rest_framework import serializers

from accounts.models import User
from analysis.models import Analysis
from datasets.models import Dataset


class AdminUserSerializer(serializers.ModelSerializer):
    dataset_count = serializers.IntegerField(read_only=True)
    analysis_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "name", "designation", "institution", "email", "role",
            "created_at", "dataset_count", "analysis_count",
        ]


class AdminDatasetSerializer(serializers.ModelSerializer):
    owner_email = serializers.CharField(source="user.email", read_only=True)
    owner_name = serializers.CharField(source="user.name", read_only=True)

    class Meta:
        model = Dataset
        fields = [
            "id", "owner_email", "owner_name", "filename", "file_size",
            "total_records", "valid_records", "validation_status",
            "is_demo", "upload_date",
        ]


class AdminAnalysisSerializer(serializers.ModelSerializer):
    owner_email = serializers.CharField(source="dataset.user.email", read_only=True)
    dataset_filename = serializers.CharField(source="dataset.filename", read_only=True)
    has_summary = serializers.SerializerMethodField()

    class Meta:
        model = Analysis
        fields = [
            "id", "code", "owner_email", "dataset_filename", "status", "stage",
            "total_topics", "total_documents", "error_message",
            "created_at", "completed_at", "has_summary",
        ]

    def get_has_summary(self, obj):
        return hasattr(obj, "summary")
