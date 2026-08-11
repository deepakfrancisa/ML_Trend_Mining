import os
from datetime import date

from rest_framework import serializers

from .models import Dataset

ARXIV_CATEGORIES = {
    "cs.LG": "Machine Learning (cs.LG)",
}
ARXIV_MIN_YEAR = 1991
ALLOWED_DATASET_EXTENSIONS = {".csv", ".json"}
INVALID_FILENAME_CHARS = set('<>:"/\\|?*')


class DatasetSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Dataset
        fields = [
            "id", "filename", "file_url", "file_size",
            "title_column", "abstract_column", "year_column", "author_column", "category_column",
            "available_columns",
            "total_records", "duplicate_records", "missing_abstracts", "missing_titles",
            "missing_years", "valid_records", "encoding_used",
            "validation_status", "validation_errors", "is_demo", "upload_date", "updated_at",
            "source", "collection_status", "collection_progress", "collection_error",
            "arxiv_category", "arxiv_start_year", "arxiv_end_year", "arxiv_sample_size_per_year",
        ]
        read_only_fields = [f for f in fields if f != "filename"]

    def get_file_url(self, obj):
        request = self.context.get("request")
        if not obj.file:
            return None
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url


class ColumnMappingSerializer(serializers.Serializer):
    title_column = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    abstract_column = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    year_column = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    author_column = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    category_column = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class ArxivCollectSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=list(ARXIV_CATEGORIES.keys()))
    start_year = serializers.IntegerField(min_value=ARXIV_MIN_YEAR, max_value=date.today().year)
    end_year = serializers.IntegerField(min_value=ARXIV_MIN_YEAR, max_value=date.today().year)
    sample_size_per_year = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    filename = serializers.CharField(max_length=255)

    def validate_filename(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Filename is required.")
        base, ext = os.path.splitext(value)
        if not base or any(ch in INVALID_FILENAME_CHARS for ch in value):
            raise serializers.ValidationError("Filename contains invalid characters.")
        if ext.lower() not in ALLOWED_DATASET_EXTENSIONS:
            raise serializers.ValidationError(
                f"Filename must end with one of: {', '.join(sorted(ALLOWED_DATASET_EXTENSIONS))}."
            )
        return value

    def validate(self, attrs):
        if attrs["end_year"] < attrs["start_year"]:
            raise serializers.ValidationError(
                {"end_year": "Ending year must not be earlier than the starting year."}
            )
        return attrs
