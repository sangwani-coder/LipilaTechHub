from django.test import TestCase
from django.contrib.auth.models import User
from smartskool.serializers import CreateaSchoolSerializer, CreateUserSerializer


class CreateaSchoolSerializerTests(TestCase):
    def test_valid_school_signup(self):
        data = {
            "username": "newuser",
            "password": "password123",
            "school_email": "newuser@example.com",
            "school_name": "New School",
            "school_address": "456 Road",
            "school_phone": "9876543210",
        }
        serializer = CreateaSchoolSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user, school = serializer.save()
        self.assertEqual(user.username, "newuser")
        self.assertEqual(school.school_name, "New School")

    def test_username_already_exists(self):
        User.objects.create_user(username="testuser", password="password123")
        data = {"username": "testuser", "password": "password123", "email": "unique@example.com", "school_name": "School", "school_address": "123 Road", "school_phone": "123456789"}
        serializer = CreateaSchoolSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("username", serializer.errors)

    def test_email_already_exists(self):
        User.objects.create_user(username="uniqueuser", password="password123", email="testuser@example.com")
        data = {"username": "uniqueuser2", "password": "password123", "email": "testuser@example.com", "school_name": "School", "school_address": "123 Road", "school_phone": "123456789"}
        serializer = CreateaSchoolSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)
