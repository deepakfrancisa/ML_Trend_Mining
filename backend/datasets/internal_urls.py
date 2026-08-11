from django.urls import path

from .internal_views import ArxivCollectionCallbackView

urlpatterns = [
    path("arxiv/<int:pk>/callback/", ArxivCollectionCallbackView.as_view(), name="dataset-arxiv-callback"),
]
