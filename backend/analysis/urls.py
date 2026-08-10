from django.urls import path

from reports.views import SummaryPDFView

from .views import (
    AnalysisDetailView, AnalysisListView, AnalysisStartView, AnalysisStatusView,
    DistributionView, EmergingTopicsView, ExplainableAIView, ExplainDocumentView,
    KeywordsView, LessCoveredTopicsView, MostCoveredTopicsView, PreprocessingView,
    RelationshipsView, ResearchGapsView, SuggestionsView, SummaryView,
    TopicDetailView, TopicModelingView, TrendsView,
)

urlpatterns = [
    path("start/", AnalysisStartView.as_view(), name="analysis-start"),
    path("", AnalysisListView.as_view(), name="analysis-list"),
    path("<int:pk>/", AnalysisDetailView.as_view(), name="analysis-detail"),
    path("<int:pk>/status/", AnalysisStatusView.as_view(), name="analysis-status"),
    path("<int:pk>/preprocessing/", PreprocessingView.as_view(), name="analysis-preprocessing"),
    path("<int:pk>/topics/", TopicModelingView.as_view(), name="analysis-topics"),
    path("<int:pk>/topics/<int:topic_pk>/", TopicDetailView.as_view(), name="analysis-topic-detail"),
    path("<int:pk>/distribution/", DistributionView.as_view(), name="analysis-distribution"),
    path("<int:pk>/keywords/", KeywordsView.as_view(), name="analysis-keywords"),
    path("<int:pk>/trends/", TrendsView.as_view(), name="analysis-trends"),
    path("<int:pk>/emerging/", EmergingTopicsView.as_view(), name="analysis-emerging"),
    path("<int:pk>/most-covered/", MostCoveredTopicsView.as_view(), name="analysis-most-covered"),
    path("<int:pk>/less-covered/", LessCoveredTopicsView.as_view(), name="analysis-less-covered"),
    path("<int:pk>/relationships/", RelationshipsView.as_view(), name="analysis-relationships"),
    path("<int:pk>/explainable-ai/", ExplainableAIView.as_view(), name="analysis-explainable-ai"),
    path("<int:pk>/explainable-ai/document/", ExplainDocumentView.as_view(), name="analysis-explain-document"),
    path("<int:pk>/research-gaps/", ResearchGapsView.as_view(), name="analysis-research-gaps"),
    path("<int:pk>/suggestions/", SuggestionsView.as_view(), name="analysis-suggestions"),
    path("<int:pk>/summary/", SummaryView.as_view(), name="analysis-summary"),
    path("<int:pk>/summary/pdf/", SummaryPDFView.as_view(), name="analysis-summary-pdf"),
]
