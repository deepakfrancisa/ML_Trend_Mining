from django.urls import path

from .views import AdminAnalysisSummaryView, AnalysesView, DatasetsView, OverviewView, UsersView

urlpatterns = [
    path("overview/", OverviewView.as_view(), name="admin-overview"),
    path("users/", UsersView.as_view(), name="admin-users"),
    path("datasets/", DatasetsView.as_view(), name="admin-datasets"),
    path("analyses/", AnalysesView.as_view(), name="admin-analyses"),
    path("analyses/<int:pk>/summary/", AdminAnalysisSummaryView.as_view(), name="admin-analysis-summary"),
]
