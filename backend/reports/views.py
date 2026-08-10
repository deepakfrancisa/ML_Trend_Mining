from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from analysis.models import Analysis

from .pdf import generate_summary_pdf


class SummaryPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_object_or_404(Analysis.objects.select_related("dataset"), pk=pk)
        if analysis.dataset.user_id != request.user.id:
            raise PermissionDenied("You do not have access to this analysis.")
        if analysis.status != Analysis.Status.COMPLETED:
            return Response({"detail": "Analysis is not completed yet."}, status=400)

        buffer = generate_summary_pdf(analysis)
        return FileResponse(
            buffer, as_attachment=True,
            filename=f"{analysis.code}-summary.pdf",
            content_type="application/pdf",
        )
