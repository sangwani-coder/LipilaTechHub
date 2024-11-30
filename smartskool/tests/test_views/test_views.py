from ..base_test_case import BaseTestCase
from smartskool.models import UserSchool


class ViewsTests(BaseTestCase):
    def test_signup_view(self):
        response = self.client.post(self.Base_url + "signup/", {
            "username": "newuser",
            "password": "password123",
            "email": "newuser@example.com",
            "school_name": "New School",
            "school_address": "456 Road",
            "school_phone": "9876543210"
        })
        self.assertEqual(response.status_code, 201)
        self.assertIn("user", response.data)

    def test_login_view(self):
        UserSchool.objects.create(user=self.user, school=self.school, role="teacher")
        response = self.client.post(self.Base_url + "login/", {"school_id": self.school.school_id, "username": "testuser", "password": "password123"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)

    def test_assign_user_to_school_view(self):
        response = self.client.post(self.Base_url + "assign-user-to-school/", {"user_id": self.user.id, "school_id": self.school.school_id, "role": "teacher"})
        self.assertEqual(response.status_code, 201)
        self.assertIn("data", response.data)
