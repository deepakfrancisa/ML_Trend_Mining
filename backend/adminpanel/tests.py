from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User


class AdminAccessTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password="AdminPass123", name="Admin",
            designation=User.Designation.HOD, institution="N/A", role=User.Role.ADMIN,
        )
        self.user = User.objects.create_user(
            email="user@example.com", password="StrongPass123", name="User",
            designation=User.Designation.STUDENT, institution="PSG", role=User.Role.USER,
        )

    def test_admin_can_access_overview(self):
        self.client.force_authenticate(user=self.admin)
        resp = self.client.get("/api/admin/overview/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("total_users", resp.data)

    def test_normal_user_cannot_access_admin_routes(self):
        self.client.force_authenticate(user=self.user)
        for path in ["/api/admin/overview/", "/api/admin/users/", "/api/admin/datasets/", "/api/admin/analyses/"]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN, path)

    def test_unauthenticated_cannot_access_admin_routes(self):
        resp = self.client.get("/api/admin/overview/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_users_list_excludes_password(self):
        self.client.force_authenticate(user=self.admin)
        resp = self.client.get("/api/admin/users/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        for user_data in resp.data:
            self.assertNotIn("password", user_data)
