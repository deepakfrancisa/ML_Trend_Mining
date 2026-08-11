import requests
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from datasets.models import Dataset

from .models import Analysis, ResearchGap, ResearchSuggestion, Topic
from .serializers import (
    AnalysisSerializer, ResearchGapSerializer, ResearchSuggestionSerializer,
    SummarySerializer, TopicRelationshipSerializer, TopicSerializer, TopicSummarySerializer,
)
from .services import start_ml_processing


def get_owned_analysis(request, pk) -> Analysis:
    analysis = get_object_or_404(Analysis.objects.select_related("dataset"), pk=pk)
    if analysis.dataset.user_id != request.user.id:
        raise PermissionDenied("You do not have access to this analysis.")
    return analysis


class AnalysisStartView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        dataset_id = request.data.get("dataset_id")
        if not dataset_id:
            return Response({"detail": "dataset_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        dataset = get_object_or_404(Dataset, pk=dataset_id, user=request.user)
        if dataset.validation_status != Dataset.ValidationStatus.VALID:
            return Response(
                {"detail": "This dataset has not passed validation yet."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        analysis = Analysis.objects.create(dataset=dataset)
        start_ml_processing(analysis)
        return Response(AnalysisSerializer(analysis).data, status=status.HTTP_202_ACCEPTED)


class AnalysisListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Analysis.objects.filter(dataset__user=request.user).select_related("dataset")
        dataset_id = request.query_params.get("dataset")
        if dataset_id:
            qs = qs.filter(dataset_id=dataset_id)
        return Response(AnalysisSerializer(qs, many=True).data)


class AnalysisDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        return Response(AnalysisSerializer(analysis).data)

    def delete(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        analysis.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AnalysisStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        stage, error = analysis.stage, analysis.error_message

        if analysis.status == Analysis.Status.PROCESSING:
            try:
                resp = requests.get(f"{settings.ML_SERVICE_URL}/status/{analysis.id}", timeout=5)
                if resp.ok:
                    live = resp.json()
                    stage = live.get("stage", stage)
                    error = live.get("error") or error
            except requests.RequestException:
                pass

        return Response({
            "id": analysis.id,
            "code": analysis.code,
            "status": analysis.status,
            "stage": stage,
            "error_message": error,
        })


class PreprocessingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        dataset = analysis.dataset
        return Response({
            "total_records": dataset.total_records,
            "valid_records": dataset.valid_records,
            "duplicate_records": dataset.duplicate_records,
            "missing_abstracts": dataset.missing_abstracts,
            "missing_titles": dataset.missing_titles,
            "missing_years": dataset.missing_years,
            "final_documents_used": analysis.total_documents,
            "outliers_reassigned": analysis.outlier_count,
            "samples": analysis.preprocessing_samples,
        })


class TopicModelingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        topics = analysis.topics.prefetch_related("keywords").order_by("-document_count")
        return Response({
            "total_topics": analysis.total_topics,
            "total_documents": analysis.total_documents,
            "outlier_count": analysis.outlier_count,
            "topics": TopicSummarySerializer(topics, many=True).data,
        })


class TopicDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk, topic_pk):
        analysis = get_owned_analysis(request, pk)
        topic = get_object_or_404(Topic.objects.prefetch_related("keywords", "trend_points"), pk=topic_pk, analysis=analysis)
        return Response(TopicSerializer(topic).data)


class DistributionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        topics = analysis.topics.order_by("-document_count")
        return Response({
            "total_documents": analysis.total_documents,
            "outlier_count": analysis.outlier_count,
            "distribution": [
                {"topic_id": t.id, "topic_name": t.topic_name, "document_count": t.document_count, "percentage": t.percentage}
                for t in topics
            ],
        })


class KeywordsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        topics = analysis.topics.prefetch_related("keywords").order_by("-document_count")
        topic_filter = request.query_params.get("topic")
        if topic_filter:
            topics = topics.filter(pk=topic_filter)
        return Response(TopicSerializer(topics, many=True).data)


class TrendsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        topics = analysis.topics.prefetch_related("trend_points").order_by("-document_count")
        return Response({
            "year_min": analysis.year_min,
            "year_max": analysis.year_max,
            "topics": [
                {
                    "topic_id": t.id,
                    "topic_name": t.topic_name,
                    "trend_classification": t.trend_classification,
                    "growth": t.growth,
                    "points": [{"year": p.year, "document_count": p.document_count, "percentage": p.percentage} for p in t.trend_points.all()],
                }
                for t in topics
            ],
        })


class EmergingTopicsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        topics = analysis.topics.filter(trend_classification="emerging").prefetch_related("keywords").order_by("-growth")
        return Response(TopicSerializer(topics, many=True).data)


class MostCoveredTopicsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        topics = analysis.topics.filter(coverage_classification="most_covered").prefetch_related("keywords").order_by("-document_count")
        return Response(TopicSerializer(topics, many=True).data)


class LessCoveredTopicsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        topics = analysis.topics.filter(coverage_classification="less_covered").prefetch_related("keywords").order_by("document_count")
        return Response(TopicSerializer(topics, many=True).data)


class RelationshipsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        rels = analysis.relationships.select_related("topic_a", "topic_b").order_by("-similarity")
        return Response(TopicRelationshipSerializer(rels, many=True).data)


class ExplainableAIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        insights = {}
        if hasattr(analysis, "summary"):
            insights = analysis.summary.explainability_insights
        topics = analysis.topics.prefetch_related("keywords").order_by("-document_count")
        return Response({
            "explainability_insights": insights,
            "topics": TopicSummarySerializer(topics, many=True).data,
        })


class ExplainDocumentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        title = request.query_params.get("title")
        if not title:
            return Response({"detail": "title query param is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            resp = requests.post(
                f"{settings.ML_SERVICE_URL}/explain",
                json={"analysis_id": analysis.id, "title": title},
                timeout=30,
            )
        except requests.RequestException:
            return Response({"detail": "ML service is unavailable."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        if resp.status_code == 404:
            return Response(
                {"detail": "Explanation unavailable for this document (ml-service cache may have expired — try re-running the analysis)."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not resp.ok:
            return Response({"detail": "Could not generate explanation."}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(resp.json())


class ResearchGapsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        gaps = analysis.research_gaps.select_related("topic_a", "topic_b").order_by("-created_at")
        return Response(ResearchGapSerializer(gaps, many=True).data)


class SuggestionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        suggestions = analysis.suggestions.order_by("-created_at")
        return Response(ResearchSuggestionSerializer(suggestions, many=True).data)


class SummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        analysis = get_owned_analysis(request, pk)
        if not hasattr(analysis, "summary"):
            return Response({"detail": "Summary not yet available."}, status=status.HTTP_404_NOT_FOUND)
        return Response(SummarySerializer(analysis.summary).data)
