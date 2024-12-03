from rest_framework.test import APITestCase
from rest_framework import status
from smartskool.models import School, Student
from django.urls import reverse
from django.contrib.auth.models import User


class TestCreatePaymentView(APITestCase):
    @classmethod
    def setUpTestData(cls):
        # Create test data
        cls.payment_url = reverse("smartskool:payment_management")
        cls.user = User.objects.create_user(
            username="testuser", password="password123", email="testuser@example.com")
        cls.school = School.objects.create(school_name="Test School", school_id=1, owner=cls.user)
        cls.student = Student.objects.create(
            id=1, first_name="John", last_name="Doe", school=cls.school
        )

    def test_create_payment_success(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": self.student.id,
            "amount": 150.0,
            "purpose": "Tuition Fee",
            "term": "Term 1",
            "description": "Payment for tuition fee"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["message"], "Payment created successfully.")
        self.assertEqual(response.data["data"]["school"], self.school.name)
        self.assertEqual(
            response.data["data"]["student"], 
            f"{self.student.first_name} {self.student.last_name}"
        )
        self.assertEqual(response.data["data"]["amount"], 150.0)
        self.assertEqual(response.data["data"]["purpose"], "Tuition Fee")

    def test_create_payment_invalid_school(self):
        data = {
            "school_id": 999,  # Non-existent school
            "student_id": self.student.id,
            "amount": 150.0,
            "purpose": "Tuition Fee",
            "term": "Term 1",
            "description": "Payment for tuition fee"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)
        self.assertEqual(response.data["school_id"], ["School does not exist."])

    def test_create_payment_invalid_student(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": 999,  # Non-existent student
            "amount": 150.0,
            "purpose": "Tuition Fee",
            "term": "Term 1",
            "description": "Payment for tuition fee"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("student_id", response.data)
        self.assertEqual(response.data["student_id"], ["Student does not exist."])

    def test_create_payment_invalid_amount(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": self.student.id,
            "amount": -10.0,  # Invalid amount
            "purpose": "Tuition Fee",
            "term": "Term 1",
            "description": "Payment for tuition fee"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount", response.data)
        self.assertEqual(response.data["amount"], ["Amount must be greater than zero."])

    def test_create_payment_missing_required_fields(self):
        data = {}  # Missing fields
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)
        self.assertIn("student_id", response.data)
        self.assertIn("amount", response.data)

    def test_create_payment_read_only_fields(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": self.student.id,
            "amount": 150.0,
            "purpose": "Tuition Fee",
            "term": "Term 1",
            "description": "Payment for tuition fee",
            "status": "Paid",  # Attempt to override read-only field
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotEqual(response.data["data"]["status"], "Paid")  # Ensure read-only field was not overridden
