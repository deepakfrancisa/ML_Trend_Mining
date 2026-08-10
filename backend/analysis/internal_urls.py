from django.urls import path

from .internal_views import AnalysisCallbackView

urlpatterns = [
    path("analysis/<int:pk>/callback/", AnalysisCallbackView.as_view(), name="analysis-callback"),
]
