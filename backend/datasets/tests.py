import io

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from datasets.models import Dataset

VALID_CSV = (
    "Title,Abstract,Authors,Year\n"
    "Deep Learning for X,This paper studies deep learning methods for X.,A. Author,2023\n"
    "Graph Neural Networks,A survey of graph neural network approaches.,B. Author,2024\n"
)

MISSING_TEXT_COLUMNS_CSV = "Foo,Bar\n1,2\n3,4\n"


def make_user(email="researcher@example.com"):
    return User.objects.create_user(
        email=email, password="StrongPass123", name="Researcher",
        designation=User.Designation.STUDENT, institution="PSG", role=User.Role.USER,
    )


class DatasetUploadTests(APITestCase):
    def setUp(self):
        self.user = make_user()
        self.client.force_authenticate(user=self.user)

    def test_upload_valid_csv(self):
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["validation_status"], "valid")
        self.assertEqual(resp.data["total_records"], 2)
        self.assertEqual(resp.data["valid_records"], 2)

    def test_upload_rejects_non_csv(self):
        file = SimpleUploadedFile("papers.txt", b"not a csv", content_type="text/plain")
        resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_rejects_empty_file(self):
        file = SimpleUploadedFile("empty.csv", b"", content_type="text/csv")
        resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_needs_mapping_when_columns_unrecognized(self):
        file = SimpleUploadedFile("odd.csv", MISSING_TEXT_COLUMNS_CSV.encode("utf-8"), content_type="text/csv")
        resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["validation_status"], "needs_mapping")

    def test_column_mapping_resolves_dataset(self):
        file = SimpleUploadedFile("odd.csv", MISSING_TEXT_COLUMNS_CSV.encode("utf-8"), content_type="text/csv")
        upload_resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        dataset_id = upload_resp.data["id"]
        resp = self.client.post(f"/api/datasets/{dataset_id}/column-mapping/", {"abstract_column": "Bar"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["validation_status"], "valid")

    def test_upload_requires_auth(self):
        self.client.force_authenticate(user=None)
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class DatasetIsolationTests(APITestCase):
    def setUp(self):
        self.user_a = make_user("a@example.com")
        self.user_b = make_user("b@example.com")
        self.client.force_authenticate(user=self.user_a)
        file = SimpleUploadedFile("papers.csv", VALID_CSV.encode("utf-8"), content_type="text/csv")
        resp = self.client.post("/api/datasets/upload/", {"file": file}, format="multipart")
        self.dataset_id = resp.data["id"]

    def test_user_sees_only_own_datasets(self):
        resp = self.client.get("/api/datasets/")
        self.assertEqual(resp.data["count"], 1)

        self.client.force_authenticate(user=self.user_b)
        resp = self.client.get("/api/datasets/")
        self.assertEqual(resp.data["count"], 0)

    def test_user_cannot_access_other_users_dataset(self):
        self.client.force_authenticate(user=self.user_b)
        resp = self.client.get(f"/api/datasets/{self.dataset_id}/")
        self.assertIn(resp.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND))
