import io

import pandas as pd
from django.core.files.base import ContentFile
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsInternalService

from .models import Dataset
from .validation import run_dataset_validation


class ArxivCollectionCallbackView(APIView):
    """Internal webhook the FastAPI ml-service calls once an arXiv collection
    job finishes (or fails). Authenticated with a shared secret token, not
    user JWTs -- mirrors analysis/internal_views.py:AnalysisCallbackView."""

    authentication_classes = []
    permission_classes = [IsInternalService]

    def post(self, request, pk):
        dataset = get_object_or_404(Dataset, pk=pk, source=Dataset.Source.ARXIV)
        payload = request.data

        if payload.get("status") != "completed":
            dataset.collection_status = Dataset.CollectionStatus.FAILED
            dataset.collection_error = payload.get("error_message", "Dataset collection failed.")
            dataset.save(update_fields=["collection_status", "collection_error"])
            return Response({"message": "Failure recorded."}, status=status.HTTP_200_OK)

        df = pd.DataFrame(payload.get("records", []))
        ext = "." + dataset.filename.rsplit(".", 1)[-1].lower()
        if ext == ".json":
            content = df.to_json(orient="records", indent=2).encode("utf-8")
        else:
            buffer = io.StringIO()
            df.to_csv(buffer, index=False)
            content = buffer.getvalue().encode("utf-8")

        dataset.file.save(dataset.filename, ContentFile(content), save=False)
        dataset.file_size = len(content)
        dataset.collection_progress = {
            "papers_collected": payload.get("papers_collected", len(df)),
            "capped": payload.get("capped", False),
        }

        try:
            run_dataset_validation(dataset)
        except Exception as exc:
            dataset.validation_status = Dataset.ValidationStatus.INVALID
            dataset.validation_errors = [f"Could not parse collected dataset: {exc}"]

        dataset.collection_status = Dataset.CollectionStatus.COMPLETED
        dataset.save()
        return Response({"message": "Results recorded."}, status=status.HTTP_200_OK)
