from rest_framework import serializers

from .models import (
    Analysis, ChatMessage, ResearchGap, ResearchSuggestion, Summary, Topic,
    TopicKeyword, TopicRelationship, TopicTrend,
)


class AnalysisSerializer(serializers.ModelSerializer):
    dataset_filename = serializers.CharField(source="dataset.filename", read_only=True)

    class Meta:
        model = Analysis
        fields = [
            "id", "code", "dataset", "dataset_filename", "status", "stage", "error_message",
            "total_topics", "total_documents", "outlier_count", "year_min", "year_max",
            "started_at", "completed_at", "created_at",
        ]
        read_only_fields = fields


class TopicKeywordSerializer(serializers.ModelSerializer):
    class Meta:
        model = TopicKeyword
        fields = ["keyword", "weight"]


class TopicTrendSerializer(serializers.ModelSerializer):
    class Meta:
        model = TopicTrend
        fields = ["year", "document_count", "percentage"]


class TopicSerializer(serializers.ModelSerializer):
    keywords = TopicKeywordSerializer(many=True, read_only=True)
    trend_points = TopicTrendSerializer(many=True, read_only=True)

    class Meta:
        model = Topic
        fields = [
            "id", "topic_id", "topic_name", "document_count", "percentage",
            "representative_docs", "trend_classification", "coverage_classification",
            "growth", "first_year", "last_year", "keywords", "trend_points",
        ]


class TopicSummarySerializer(serializers.ModelSerializer):
    """Lighter-weight topic serializer (no keyword/trend expansion) for list views."""

    top_keywords = serializers.SerializerMethodField()

    class Meta:
        model = Topic
        fields = [
            "id", "topic_id", "topic_name", "document_count", "percentage",
            "trend_classification", "coverage_classification", "growth", "top_keywords",
        ]

    def get_top_keywords(self, obj):
        return [k.keyword for k in obj.keywords.all()[:5]]


class TopicRelationshipSerializer(serializers.ModelSerializer):
    topic_a_name = serializers.CharField(source="topic_a.topic_name", read_only=True)
    topic_b_name = serializers.CharField(source="topic_b.topic_name", read_only=True)

    class Meta:
        model = TopicRelationship
        fields = ["id", "topic_a", "topic_a_name", "topic_b", "topic_b_name", "similarity"]


class ResearchGapSerializer(serializers.ModelSerializer):
    topic_a_name = serializers.CharField(source="topic_a.topic_name", read_only=True)
    topic_b_name = serializers.SerializerMethodField()

    class Meta:
        model = ResearchGap
        fields = [
            "id", "topic_a", "topic_a_name", "topic_b", "topic_b_name",
            "overlap_level", "recent_trend", "potential_direction", "evidence", "created_at",
        ]

    def get_topic_b_name(self, obj):
        return obj.topic_b.topic_name if obj.topic_b else None


class ResearchSuggestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResearchSuggestion
        fields = [
            "id", "title", "description", "evidence", "supporting_topics",
            "keywords", "research_question", "created_at",
        ]


class SummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Summary
        fields = [
            "dataset_overview", "major_findings", "topic_insights",
            "explainability_insights", "research_opportunities",
            "recommended_directions", "generated_at",
        ]


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ["id", "role", "content", "is_dataset_derived", "created_at"]
        read_only_fields = fields
