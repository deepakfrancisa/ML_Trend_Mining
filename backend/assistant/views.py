from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from analysis.models import ChatMessage
from analysis.serializers import ChatMessageSerializer
from analysis.views import get_owned_analysis

from .context_builder import build_system_prompt
from .ollama_client import OllamaUnavailable, chat as ollama_chat

MAX_HISTORY_MESSAGES = 20


class ChatView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        analysis_id = request.query_params.get("analysis_id")
        if not analysis_id:
            return Response({"detail": "analysis_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        analysis = get_owned_analysis(request, analysis_id)
        messages = analysis.chat_messages.order_by("created_at")
        return Response(ChatMessageSerializer(messages, many=True).data)

    def post(self, request):
        analysis_id = request.data.get("analysis_id")
        message = (request.data.get("message") or "").strip()
        if not analysis_id or not message:
            return Response({"detail": "analysis_id and message are required."}, status=status.HTTP_400_BAD_REQUEST)

        analysis = get_owned_analysis(request, analysis_id)
        if analysis.status != analysis.Status.COMPLETED:
            return Response(
                {"detail": "The assistant is only available once the analysis has completed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ChatMessage.objects.create(analysis=analysis, role=ChatMessage.Role.USER, content=message)

        history_qs = analysis.chat_messages.order_by("-created_at")[: MAX_HISTORY_MESSAGES + 1]
        history = [
            {"role": m.role, "content": m.content}
            for m in reversed(list(history_qs))
            if m.content != message or m.role != ChatMessage.Role.USER
        ][-MAX_HISTORY_MESSAGES:]

        system_prompt = build_system_prompt(analysis)

        try:
            reply = ollama_chat(system_prompt, history, message)
        except OllamaUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        assistant_msg = ChatMessage.objects.create(
            analysis=analysis, role=ChatMessage.Role.ASSISTANT, content=reply,
        )
        return Response(ChatMessageSerializer(assistant_msg).data, status=status.HTTP_201_CREATED)
