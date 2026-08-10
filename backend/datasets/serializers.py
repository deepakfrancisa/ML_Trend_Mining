from rest_framework import serializers

from .models import Dataset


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
