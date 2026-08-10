from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from analysis.models import Analysis, ChatMessage
from datasets.models import Dataset

VALID_CSV = (
    "Title,Abstract,Authors,Year\n"
    "Deep Learning for X,This paper studies deep learning methods for X.,A. Author,2023\n"
)


class AssistantChatTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="a@example.com", password="StrongPass123", name="Researcher",
            designation=User.Designation.STUDENT, institution="PSG", role=User.Role.USER,
        )
        self.client.force_authenticate(user=self.user)
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        upload = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        dataset = Dataset.objects.get(pk=upload.data["id"])
        self.analysis = Analysis.objects.create(dataset=dataset, status=Analysis.Status.COMPLETED)

    @patch("assistant.views.ollama_chat")
    def test_chat_creates_messages(self, mock_chat):
        mock_chat.return_value = "Based on your uploaded dataset: ..."
        resp = self.client.post("/api/assistant/chat/", {"analysis_id": self.analysis.id, "message": "Hello"})
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ChatMessage.objects.filter(analysis=self.analysis).count(), 2)
        mock_chat.assert_called_once()

    def test_chat_requires_completed_analysis(self):
        self.analysis.status = Analysis.Status.PROCESSING
        self.analysis.save()
        resp = self.client.post("/api/assistant/chat/", {"analysis_id": self.analysis.id, "message": "Hello"})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("assistant.views.ollama_chat")
    def test_chat_handles_ollama_unavailable(self, mock_chat):
        from assistant.ollama_client import OllamaUnavailable
        mock_chat.side_effect = OllamaUnavailable("model not running")
        resp = self.client.post("/api/assistant/chat/", {"analysis_id": self.analysis.id, "message": "Hello"})
        self.assertEqual(resp.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    def test_other_user_cannot_chat_on_analysis(self):
        other = User.objects.create_user(
            email="b@example.com", password="StrongPass123", name="Other",
            designation=User.Designation.STUDENT, institution="PSG", role=User.Role.USER,
        )
        self.client.force_authenticate(user=other)
        resp = self.client.post("/api/assistant/chat/", {"analysis_id": self.analysis.id, "message": "Hello"})
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
