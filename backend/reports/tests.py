from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from analysis.models import Analysis, Summary, Topic, TopicKeyword
from datasets.models import Dataset

VALID_CSV = (
    "Title,Abstract,Authors,Year\n"
    "Deep Learning for X,This paper studies deep learning methods for X.,A. Author,2023\n"
)


class SummaryPDFTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="a@example.com", password="StrongPass123", name="Researcher",
            designation=User.Designation.STUDENT, institution="PSG", role=User.Role.USER,
        )
        self.client.force_authenticate(user=self.user)
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        upload = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        dataset = Dataset.objects.get(pk=upload.data["id"])
        self.analysis = Analysis.objects.create(
            dataset=dataset, status=Analysis.Status.COMPLETED,
            total_topics=1, total_documents=1, year_min=2023, year_max=2023,
        )
        topic = Topic.objects.create(
            analysis=self.analysis, topic_id=0, topic_name="Deep Learning",
            document_count=1, percentage=100.0, trend_classification="stable",
            coverage_classification="most_covered",
        )
        TopicKeyword.objects.create(topic=topic, keyword="deep", weight=0.9)
        Summary.objects.create(
            analysis=self.analysis,
            dataset_overview={"total_records": 1, "valid_records": 1, "year_range": "2023-2023"},
            major_findings={"major_trends": "Stable dataset."},
        )

    def test_pdf_export_returns_valid_pdf(self):
        resp = self.client.get(f"/api/analysis/{self.analysis.id}/summary/pdf/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp["Content-Type"], "application/pdf")
        content = b"".join(resp.streaming_content) if resp.streaming else resp.content
        self.assertTrue(content.startswith(b"%PDF"))

    def test_pdf_export_requires_completed_analysis(self):
        self.analysis.status = Analysis.Status.PROCESSING
        self.analysis.save()
        resp = self.client.get(f"/api/analysis/{self.analysis.id}/summary/pdf/")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
