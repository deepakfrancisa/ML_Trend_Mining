from django.db.models import Count
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from analysis.models import Analysis
from core.permissions import IsAdminRole
from datasets.models import Dataset

from .serializers import AdminAnalysisSerializer, AdminDatasetSerializer, AdminUserSerializer


class OverviewView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        analyses = Analysis.objects.all()
        recent = (
            Analysis.objects.select_related("dataset", "dataset__user")
            .order_by("-created_at")[:10]
        )
        return Response({
            "total_users": User.objects.filter(role=User.Role.USER).count(),
            "total_datasets": Dataset.objects.count(),
            "total_analyses": analyses.count(),
            "completed_analyses": analyses.filter(status=Analysis.Status.COMPLETED).count(),
            "failed_analyses": analyses.filter(status=Analysis.Status.FAILED).count(),
            "processing_analyses": analyses.filter(status=Analysis.Status.PROCESSING).count(),
            "recent_activity": AdminAnalysisSerializer(recent, many=True).data,
        })


class UsersView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        users = (
            User.objects.filter(role=User.Role.USER)
            .annotate(dataset_count=Count("datasets", distinct=True))
            .order_by("-created_at")
        )
        data = []
        for u in users:
            analysis_count = Analysis.objects.filter(dataset__user=u).count()
            item = AdminUserSerializer(u).data
            item["dataset_count"] = u.dataset_count
            item["analysis_count"] = analysis_count
            data.append(item)
        return Response(data)


class DatasetsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        datasets = Dataset.objects.select_related("user").order_by("-upload_date")
        return Response(AdminDatasetSerializer(datasets, many=True).data)


class AnalysesView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        analyses = Analysis.objects.select_related("dataset", "dataset__user").order_by("-created_at")
        return Response(AdminAnalysisSerializer(analyses, many=True).data)
