from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from smartskool.models import School, SchoolTeacherSponsor
from django.urls import reverse

class RegularUserLoginViewTestsSetup(APITestCase):
    def setUp(self):
        # Create a user
        self.user = User.objects.create_user(
            username="testuser",
            password="password123",
            email="testuser@example.com"
        )

        # Create a school
        self.school = School.objects.create(
            school_name="Test School",
            school_address="123 Street",
            school_phone="1234567890",
            school_email="school@example.com",
            owner=self.user
        )

        # Assign the user to the school
        self.user_school = SchoolTeacherSponsor.objects.create(
            user=self.user,
            school=self.school,
            role="teacher"
        )

        # Define login URL
        self.login_url = reverse('smartskool:login')  # Update this with your actual login endpoint


class RegularUserLoginViewTests(RegularUserLoginViewTestsSetup):
    def test_successful_login(self):
        """Test login with valid credentials and valid school association"""
        data = {
            "school_id": self.school.school_id,
            "username": "testuser",
            "password": "password123"
        }
        response = self.client.post(self.login_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)
        self.assertIn("school_id", response.data)
        self.assertIn("school", response.data)
        self.assertEqual(response.data["message"], "Login successful.")

        # Verify that the token exists
        token = Token.objects.get(user=self.user)
        self.assertEqual(response.data["token"], token.key)

    def test_invalid_school_id(self):
        """Test login with an invalid school ID"""
        data = {
            "school_id": 999,  # Non-existent school ID
            "username": "testuser",
            "password": "password123"
        }
        response = self.client.post(self.login_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)
        self.assertEqual(response.data["school_id"][0], "Invalid school ID.")

    def test_invalid_username_or_password(self):
        """Test login with incorrect username or password"""
        data = {
            "school_id": self.school.school_id,
            "username": "wronguser",
            "password": "wrongpassword"
        }
        response = self.client.post(self.login_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)
        self.assertEqual(response.data["non_field_errors"][0], "Invalid username or password.")

    def test_user_not_associated_with_school(self):
        """Test login when the user is not associated with the given school"""
        # Create another school without associating the user
        other_school = School.objects.create(
            school_name="Other School",
            school_address="456 Street",
            school_phone="9876543210",
            school_email="otherschool@example.com",
            owner=self.user
        )

        data = {
            "school_id": other_school.school_id,
            "username": "testuser",
            "password": "password123"
        }
        response = self.client.post(self.login_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)
        self.assertEqual(response.data["non_field_errors"][0], "User is not associated with this school.")
