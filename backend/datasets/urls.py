from django.urls import path

from .views import (
    ArxivCollectView, DatasetColumnMappingView, DatasetDetailView, DatasetListView, DatasetUploadView,
)

urlpatterns = [
    path("upload/", DatasetUploadView.as_view(), name="dataset-upload"),
    path("arxiv/collect/", ArxivCollectView.as_view(), name="dataset-arxiv-collect"),
    path("", DatasetListView.as_view(), name="dataset-list"),
    path("<int:pk>/", DatasetDetailView.as_view(), name="dataset-detail"),
    path("<int:pk>/column-mapping/", DatasetColumnMappingView.as_view(), name="dataset-column-mapping"),
]
