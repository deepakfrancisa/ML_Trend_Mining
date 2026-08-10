from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsOwner

from .models import Dataset
from .serializers import ColumnMappingSerializer, DatasetSerializer
from .validation import build_validation_report, detect_columns, read_csv_any_encoding

ALLOWED_EXTENSIONS = {".csv"}


class DatasetListView(generics.ListAPIView):
    serializer_class = DatasetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Dataset.objects.filter(user=self.request.user)


class DatasetDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = DatasetSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        return Dataset.objects.filter(user=self.request.user)


def _run_validation(dataset: Dataset):
    """Read the stored CSV, auto-detect columns (respecting any already-set
    mapping), and populate the validation report fields on `dataset`."""
    df, encoding = read_csv_any_encoding(dataset.file.path)
    dataset.encoding_used = encoding
    dataset.available_columns = list(df.columns)

    auto = detect_columns(df.columns)
    mapping = {
        "title_column": dataset.title_column or auto["title_column"],
        "abstract_column": dataset.abstract_column or auto["abstract_column"],
        "year_column": dataset.year_column or auto["year_column"],
        "author_column": dataset.author_column or auto["author_column"],
        "category_column": dataset.category_column or auto["category_column"],
    }
    for key, value in mapping.items():
        setattr(dataset, key, value)

    if not mapping["title_column"] and not mapping["abstract_column"]:
        dataset.validation_status = Dataset.ValidationStatus.NEEDS_MAPPING
        dataset.validation_errors = [
            "Could not automatically identify a title or abstract column. "
            "Please map the columns manually."
        ]
        return dataset

    report = build_validation_report(df, mapping)
    dataset.total_records = report["total_records"]
    dataset.duplicate_records = report["duplicate_records"]
    dataset.missing_abstracts = report["missing_abstracts"]
    dataset.missing_titles = report["missing_titles"]
    dataset.missing_years = report["missing_years"]
    dataset.valid_records = report["valid_records"]
    dataset.validation_errors = report["errors"]
    dataset.validation_status = (
        Dataset.ValidationStatus.INVALID if report["valid_records"] == 0
        else Dataset.ValidationStatus.VALID
    )
    return dataset


class DatasetUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response({"detail": "No file uploaded."}, status=status.HTTP_400_BAD_REQUEST)

        import os
        ext = os.path.splitext(upload.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return Response(
                {"detail": "Only .csv files are accepted."}, status=status.HTTP_400_BAD_REQUEST
            )
        if upload.size == 0:
            return Response({"detail": "The uploaded file is empty."}, status=status.HTTP_400_BAD_REQUEST)

        dataset = Dataset.objects.create(
            user=request.user, filename=upload.name, file=upload, file_size=upload.size
        )

        try:
            _run_validation(dataset)
        except Exception as exc:
            dataset.validation_status = Dataset.ValidationStatus.INVALID
            dataset.validation_errors = [f"Could not parse file: {exc}"]
        dataset.save()

        return Response(
            DatasetSerializer(dataset, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class DatasetColumnMappingView(APIView):
    permission_classes = [IsAuthenticated, IsOwner]

    def get_object(self, request, pk):
        dataset = generics.get_object_or_404(Dataset, pk=pk, user=request.user)
        return dataset

    def post(self, request, pk):
        dataset = self.get_object(request, pk)
        serializer = ColumnMappingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        for field in ["title_column", "abstract_column", "year_column", "author_column", "category_column"]:
            value = serializer.validated_data.get(field)
            if value:
                setattr(dataset, field, value)

        try:
            df, encoding = read_csv_any_encoding(dataset.file.path)
            dataset.encoding_used = encoding
            mapping = {
                "title_column": dataset.title_column,
                "abstract_column": dataset.abstract_column,
                "year_column": dataset.year_column,
                "author_column": dataset.author_column,
                "category_column": dataset.category_column,
            }
            report = build_validation_report(df, mapping)
            dataset.total_records = report["total_records"]
            dataset.duplicate_records = report["duplicate_records"]
            dataset.missing_abstracts = report["missing_abstracts"]
            dataset.missing_titles = report["missing_titles"]
            dataset.missing_years = report["missing_years"]
            dataset.valid_records = report["valid_records"]
            dataset.validation_errors = report["errors"]
            dataset.validation_status = (
                Dataset.ValidationStatus.INVALID if report["valid_records"] == 0
                else Dataset.ValidationStatus.VALID
            )
        except Exception as exc:
            dataset.validation_status = Dataset.ValidationStatus.INVALID
            dataset.validation_errors = [f"Could not parse file: {exc}"]

        dataset.save()
        return Response(DatasetSerializer(dataset, context={"request": request}).data)
