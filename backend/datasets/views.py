from datetime import timedelta

from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsOwner

from .arxiv_service import start_arxiv_collection
from .models import Dataset
from .serializers import ArxivCollectSerializer, ColumnMappingSerializer, DatasetSerializer
from .validation import build_validation_report, read_dataset_any_format, run_dataset_validation

ALLOWED_EXTENSIONS = {".csv"}
_run_validation = run_dataset_validation

# Safety net: an arXiv collection is time-boxed on the ml-service side (5
# minutes when a sample_size_per_year is given, 8 minutes when collecting
# every paper in the range -- see ml-service/app/arxiv_jobs.py), but if that
# job ever crashes, gets killed by a redeploy, or its callback can't reach
# Django, the row would otherwise stay "collecting" forever with a spinner
# that never resolves. Any row still queued/collecting well past the longer
# of those two budgets is self-healed to "failed" the next time it's read, so
# the frontend always eventually reaches a terminal state. Must stay above
# the ml-service's own 8-minute ceiling or this fires while a legitimate
# "collect everything" job is still running.
COLLECTION_TIMEOUT = timedelta(minutes=10)


def _fail_stale_collections():
    Dataset.objects.filter(
        source=Dataset.Source.ARXIV,
        collection_status__in=[Dataset.CollectionStatus.QUEUED, Dataset.CollectionStatus.COLLECTING],
        upload_date__lt=timezone.now() - COLLECTION_TIMEOUT,
    ).update(
        collection_status=Dataset.CollectionStatus.FAILED,
        collection_error="Dataset collection timed out. Please try again.",
    )


class DatasetListView(generics.ListAPIView):
    serializer_class = DatasetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        _fail_stale_collections()
        return Dataset.objects.filter(user=self.request.user)


class DatasetDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = DatasetSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        _fail_stale_collections()
        return Dataset.objects.filter(user=self.request.user)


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
            df, encoding = read_dataset_any_format(dataset.file.path)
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


class ArxivCollectView(APIView):
    """Starts an async job that fetches papers from arXiv and turns them into a
    Dataset, mirroring the upload flow but sourced from the arXiv API instead
    of a user-supplied file."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        _fail_stale_collections()
        if Dataset.objects.filter(
            user=request.user,
            source=Dataset.Source.ARXIV,
            collection_status__in=[Dataset.CollectionStatus.QUEUED, Dataset.CollectionStatus.COLLECTING],
        ).exists():
            return Response(
                {"detail": "A dataset is already being prepared. Please wait for it to finish."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = ArxivCollectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        dataset = Dataset.objects.create(
            user=request.user,
            filename=data["filename"],
            source=Dataset.Source.ARXIV,
            collection_status=Dataset.CollectionStatus.QUEUED,
            arxiv_category=data["category"],
            arxiv_start_year=data["start_year"],
            arxiv_end_year=data["end_year"],
            arxiv_sample_size_per_year=data.get("sample_size_per_year"),
        )

        start_arxiv_collection(dataset)

        return Response(
            DatasetSerializer(dataset, context={"request": request}).data,
            status=status.HTTP_202_ACCEPTED,
        )
