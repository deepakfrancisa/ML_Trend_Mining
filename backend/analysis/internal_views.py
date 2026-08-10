from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsInternalService

from .models import Analysis
from .services import persist_results


class AnalysisCallbackView(APIView):
    """Internal webhook the FastAPI ml-service calls when a job finishes (or fails).
    Authenticated with a shared secret token, not user JWTs — JWTAuthentication is
    disabled here so it doesn't reject the non-JWT bearer token before our
    permission check runs."""

    authentication_classes = []
    permission_classes = [IsInternalService]

    def post(self, request, pk):
        analysis = get_object_or_404(Analysis, pk=pk)
        persist_results(analysis, request.data)
        return Response({"message": "Results recorded."}, status=status.HTTP_200_OK)
