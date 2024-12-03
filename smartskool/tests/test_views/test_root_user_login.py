from rest_framework.test import APITestCase
from django.contrib.auth.models import User
from django.urls import reverse
from smartskool.models import School

class TestRootUserLoginView(APITestCase):
    def setUp(self):
        self.url = reverse('smartskool:login_root')
        # Create an admin (superuser) and a regular user
        self.admin_user = User.objects.create_user(
            email="admin@example.com",
            username="admin",
            password="adminpassword123"
        )
        self.school = School.objects.create(
            school_name="Test School",
            school_address="123 Street",
            school_phone="1234567890",
            school_email="school@example.com",
            owner=self.admin_user
        )
        self.regular_user = User.objects.create_user(
            email="user@example.com",
            username="user",
            password="userpassword123"
        )

    def test_admin_login_success(self):

        data = {
            "username": "admin",
            "password": "adminpassword123"
        }
        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["message"], "Admin login successful.")
        self.assertIn("token", response.data)
        self.assertIn("school_id", response.data)

    def test_admin_login_invalid_password(self):

        data = {
            "username": "admin",
            "password": "wrongpassword"
        }
        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("non_field_errors", response.data)
        self.assertEqual(response.data["non_field_errors"], [
                         "Invalid email or password."])

    def test_admin_login_non_admin_user(self):

        data = {
            "username": "user",
            "password": "userpassword123"
        }
        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("non_field_errors", response.data)
        self.assertEqual(response.data["non_field_errors"], [
                         "Access restricted to admin users."])

    def test_admin_login_invalid_email(self):

        data = {
            "username": "nonexistent@example.com",
            "password": "adminpassword123"
        }
        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("non_field_errors", response.data)
        self.assertEqual(response.data["non_field_errors"], [
                         "Invalid email or password."])
