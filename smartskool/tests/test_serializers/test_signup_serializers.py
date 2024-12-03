from django.test import TestCase
from django.contrib.auth.models import User
from smartskool.serializers import CreateaSchoolSerializer, CreateUserSerializer
from unittest.mock import patch
from smartskool.models import School

class CreateaSchoolSerializerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="password123", email="testuser@example.com")
        self.school = School.objects.create(school_name="Test School", school_address="123 Street", school_id=123400,
                                            school_phone="1234567890", school_email="school@example.com", owner=self.user)

    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_valid_school_signup(self, mock_sch_id):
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
        data = {"username": "testuser", "password": "password123", "school_email": "unique@example.com",
                "school_name": "School", "school_address": "123 Road", "school_phone": "123456789"}
        serializer = CreateaSchoolSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("username", serializer.errors)

    def test_email_already_exists(self):
        User.objects.create_user(
            username="uniqueuser", password="password123", email="testuser@example.com")
        data = {"username": "uniqueuser2", "password": "password123", "school_email": "testuser@example.com",
                "school_name": "School", "school_address": "123 Road", "school_phone": "123456789"}
        serializer = CreateaSchoolSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)

    def test_valid_teacher_signup(self):
        data = {
            'username': ' newteacher',
            'password': 'test_pass',
            'school_id': 123400,
            'email': 'tr@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': ' teacher',
        }
        serializer = CreateUserSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user, teacher = serializer.save()
        self.assertEqual(user.username, "newteacher")
        self.assertEqual(teacher.school.school_name, "Test School")

    def test_valid_sponsor_signup(self):
        data = {
            'username': ' test_sponsor',
            'password': 'test_pass',
            'school_id': 123400,
            'email': 'sp@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': 'sponsor'
        }
        serializer = CreateUserSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user, teacher = serializer.save()
        self.assertEqual(user.username, "test_sponsor")
        self.assertEqual(teacher.school.school_name, "Test School")
