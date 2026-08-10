from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User

VALID_PAYLOAD = {
    "name": "Jane Researcher",
    "designation": "student",
    "institution": "PSG College",
    "email": "jane@example.com",
    "password": "StrongPass123",
    "confirm_password": "StrongPass123",
}


class RegistrationTests(APITestCase):
    def test_register_success(self):
        resp = self.client.post("/api/auth/register/", VALID_PAYLOAD)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="jane@example.com").exists())
        user = User.objects.get(email="jane@example.com")
        self.assertEqual(user.role, User.Role.USER)
        self.assertNotEqual(user.password, "StrongPass123")  # hashed, not plaintext

    def test_register_password_mismatch(self):
        payload = {**VALID_PAYLOAD, "confirm_password": "Different123"}
        resp = self.client.post("/api/auth/register/", payload)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_duplicate_email(self):
        self.client.post("/api/auth/register/", VALID_PAYLOAD)
        resp = self.client.post("/api/auth/register/", VALID_PAYLOAD)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_missing_required_field(self):
        payload = {**VALID_PAYLOAD, "name": ""}
        resp = self.client.post("/api/auth/register/", payload)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_invalid_email(self):
        payload = {**VALID_PAYLOAD, "email": "not-an-email"}
        resp = self.client.post("/api/auth/register/", payload)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(APITestCase):
    def setUp(self):
        self.client.post("/api/auth/register/", VALID_PAYLOAD)
        self.admin = User.objects.create_user(
            email="admin@example.com", password="AdminPass123", name="Admin",
            designation=User.Designation.HOD, institution="N/A", role=User.Role.ADMIN,
        )

    def test_login_success(self):
        resp = self.client.post("/api/auth/login/", {"email": "jane@example.com", "password": "StrongPass123"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)

    def test_login_wrong_password(self):
        resp = self.client.post("/api/auth/login/", {"email": "jane@example.com", "password": "wrong"})
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_cannot_use_user_login(self):
        resp = self.client.post("/api/auth/login/", {"email": "admin@example.com", "password": "AdminPass123"})
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_cannot_use_admin_login(self):
        resp = self.client.post(
            "/api/auth/admin/login/", {"email": "jane@example.com", "password": "StrongPass123"}
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_login_success(self):
        resp = self.client.post(
            "/api/auth/admin/login/", {"email": "admin@example.com", "password": "AdminPass123"}
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_profile_requires_auth(self):
        resp = self.client.get("/api/auth/profile/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_returns_user_data(self):
        login = self.client.post("/api/auth/login/", {"email": "jane@example.com", "password": "StrongPass123"})
        token = login.data["access"]
        resp = self.client.get("/api/auth/profile/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["email"], "jane@example.com")
        self.assertNotIn("password", resp.data)
