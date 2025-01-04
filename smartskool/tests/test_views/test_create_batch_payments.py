from rest_framework.test import APITestCase
from rest_framework import status
from smartskool.models import PrimaryStudent, School, PrimaryPayment, Classroom
from django.urls import reverse
from django.contrib.auth.models import User


class CreateClassPaymentsViewTests(APITestCase):
    def setUp(self):
        # Create a test school
        self.user = User.objects.create_user(
            username="testuser", password="password123", email="testuser@example.com")
        self.school = School.objects.create(school_name="Test School", owner=self.user)

        # Create a test class
        self.student_class = Classroom.objects.create(name="Grade 5", school=self.school, tuition_fee=100)

        # Create test students
        self.student1 = PrimaryStudent.objects.create(
            first_name="John", last_name="Doe", classroom=self.student_class, school=self.school
        )
        self.student2 = PrimaryStudent.objects.create(
            first_name="Jane", last_name="Smith", classroom=self.student_class, school=self.school
        )

        # Set up the API endpoint
        self.url = reverse("smartskool:create_bulky_payment")  # Update with your actual URL name

    def test_create_payments_success(self):
        """Test creating payments for a class successfully."""
        data = {
            "school_id": self.school.school_id,
            "class_id": self.student_class.id,
            "amount": 100.0,
            "purpose": "tuition",
            "term": "two",
            "description": "PrimaryPayment for second term"
        }
        response = self.client.post(self.url, data, format="json")
        
        # Check response status
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check the response data
        self.assertIn("payments", response.data)
        self.assertEqual(len(response.data["payments"]), 2)  # 2 students in the class

        # Check if payments were created in the database
        payments = PrimaryPayment.objects.filter(school=self.school)
        self.assertEqual(payments.count(), 2)

        # Verify details of the first payment
        payment1 = payments.first()
        self.assertEqual(payment1.amount_due, 100.0)
        self.assertEqual(payment1.purpose, "tuition")
        self.assertEqual(payment1.term, "two")
        self.assertEqual(payment1.description, "PrimaryPayment for second term")

    def test_create_payments_class_not_found(self):
        """Test error when the specified class does not exist."""
        data = {
            "school_id": self.school.school_id,
            "class_id": 999,  # Non-existent class ID
            "amount": 100.0,
        }
        response = self.client.post(self.url, data, format="json")

        # Check response status
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        # Check the response data
        self.assertIn("error", response.data)
        self.assertEqual(response.data["error"], "Class not found.")

    def test_create_payments_no_students_in_class(self):
        """Test error when the class has no students."""
        empty_class = Classroom.objects.create(name="Grade 6", school=self.school, tuition_fee=123)
        data = {
            "school_id": self.school.school_id,
            "class_id": empty_class.id,
            "amount": 100.0,
        }
        response = self.client.post(self.url, data, format="json")

        # Check response status
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Check the response data
        self.assertIn("error", response.data)
        self.assertEqual(response.data["error"], "No students found in the specified class.")

    def test_create_payments_invalid_amount(self):
        """Test error when the amount is invalid (<= 0)."""
        data = {
            "class_id": self.student_class.id,
            "school_id": self.school.school_id,
            "amount": -10.0,  # Invalid amount
        }
        response = self.client.post(self.url, data, format="json")

        # Check response status
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Check the response data
        self.assertIn("amount", response.data)
        self.assertEqual(response.data["amount"], ["Amount must be greater than zero."])

    def test_partial_data(self):
        """Test error when required data is missing."""
        data = {
            "school_id": self.school.school_id,
            "class_id": self.student_class.id,  # Missing "amount"
        }
        response = self.client.post(self.url, data, format="json")

        # Check response status
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Check the response data
        self.assertIn("amount", response.data)
        self.assertEqual(response.data["amount"], ["This field is required."])
