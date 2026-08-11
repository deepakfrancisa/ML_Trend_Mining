from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from analysis.models import Analysis
from datasets.models import Dataset

VALID_CSV = (
    "Title,Abstract,Authors,Year\n"
    "Deep Learning for X,This paper studies deep learning methods for X.,A. Author,2023\n"
    "Graph Neural Networks,A survey of graph neural network approaches.,B. Author,2024\n"
)


def make_user(email):
    return User.objects.create_user(
        email=email, password="StrongPass123", name="Researcher",
        designation=User.Designation.STUDENT, institution="PSG", role=User.Role.USER,
    )


class AnalysisStartTests(APITestCase):
    def setUp(self):
        self.user = make_user("a@example.com")
        self.client.force_authenticate(user=self.user)
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        self.dataset_id = resp.data["id"]

    @patch("analysis.services.requests.post")
    def test_start_analysis_success(self, mock_post):
        resp = self.client.post("/api/analysis/start/", {"dataset_id": self.dataset_id})
        self.assertEqual(resp.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(resp.data["status"], "processing")
        mock_post.assert_called_once()

    def test_start_analysis_requires_dataset_id(self):
        resp = self.client.post("/api/analysis/start/", {})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_start_analysis_rejects_invalid_dataset(self):
        Dataset.objects.filter(pk=self.dataset_id).update(validation_status=Dataset.ValidationStatus.INVALID)
        resp = self.client.post("/api/analysis/start/", {"dataset_id": self.dataset_id})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_start_analysis_rejects_other_users_dataset(self):
        make_user("b@example.com")
        self.client.force_authenticate(user=User.objects.get(email="b@example.com"))
        resp = self.client.post("/api/analysis/start/", {"dataset_id": self.dataset_id})
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)


class AnalysisIsolationTests(APITestCase):
    def setUp(self):
        self.user_a = make_user("a@example.com")
        self.user_b = make_user("b@example.com")
        self.client.force_authenticate(user=self.user_a)
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        upload = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        dataset = Dataset.objects.get(pk=upload.data["id"])
        self.analysis = Analysis.objects.create(dataset=dataset, status=Analysis.Status.COMPLETED)

    def test_owner_can_view_analysis(self):
        resp = self.client.get(f"/api/analysis/{self.analysis.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_other_user_cannot_view_analysis(self):
        self.client.force_authenticate(user=self.user_b)
        resp = self.client.get(f"/api/analysis/{self.analysis.id}/")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_summary_not_found_before_completion(self):
        resp = self.client.get(f"/api/analysis/{self.analysis.id}/summary/")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_owner_can_delete_analysis(self):
        analysis_id = self.analysis.id
        resp = self.client.delete(f"/api/analysis/{analysis_id}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Analysis.objects.filter(pk=analysis_id).exists())

    def test_other_user_cannot_delete_analysis(self):
        self.client.force_authenticate(user=self.user_b)
        resp = self.client.delete(f"/api/analysis/{self.analysis.id}/")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Analysis.objects.filter(pk=self.analysis.id).exists())


class InternalCallbackAuthTests(APITestCase):
    def setUp(self):
        self.user = make_user("a@example.com")
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        self.client.force_authenticate(user=self.user)
        upload = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        dataset = Dataset.objects.get(pk=upload.data["id"])
        self.analysis = Analysis.objects.create(dataset=dataset)
        self.client.force_authenticate(user=None)

    def test_callback_rejects_missing_token(self):
        resp = self.client.post(f"/api/internal/analysis/{self.analysis.id}/callback/", {"status": "completed"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_callback_rejects_wrong_token(self):
        resp = self.client.post(
            f"/api/internal/analysis/{self.analysis.id}/callback/", {"status": "completed"}, format="json",
            HTTP_AUTHORIZATION="Bearer wrong-token",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_callback_accepts_correct_token(self):
        from django.conf import settings
        resp = self.client.post(
            f"/api/internal/analysis/{self.analysis.id}/callback/",
            {"status": "failed", "error_message": "boom"}, format="json",
            HTTP_AUTHORIZATION=f"Bearer {settings.ML_SERVICE_CALLBACK_TOKEN}",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.analysis.refresh_from_db()
        self.assertEqual(self.analysis.status, Analysis.Status.FAILED)
