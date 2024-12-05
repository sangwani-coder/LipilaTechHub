from rest_framework import status
from ..base_test_case import MyBaseTestCase


class TestCreatePaymentView(MyBaseTestCase):
    
    def test_create_payment_success(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": self.student.id,
            "amount_due": 150.0,
            "purpose": "tuition",
            "term": "one",
            "description": "Payment for tuition"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["message"], "Payment created successfully.")
        self.assertEqual(response.data["data"]["school"], self.school.school_name)
        self.assertEqual(
            response.data["data"]["student"], 
            f"{self.student.first_name} {self.student.last_name}"
        )
        self.assertEqual(response.data["data"]["amount"], 150.0)
        self.assertEqual(response.data["data"]["purpose"], "tuition")

    def test_create_payment_invalid_school(self):
        data = {
            "school_id": 999,  # Non-existent school
            "student_id": self.student.id,
            "amount_due": 150.0,
            "purpose": "tuition",
            "term": "one",
            "description": "Payment for tuition"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)
        self.assertEqual(response.data["school_id"], ["School does not exist."])

    def test_create_payment_invalid_student(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": 999,  # Non-existent student
            "amount_due": 150.0,
            "purpose": "tuition",
            "term": "one",
            "description": "Payment for tuition"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("student_id", response.data)
        self.assertEqual(response.data["student_id"], ["Student does not exist."])

    def test_create_payment_invalid_amount(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": self.student.id,
            "amount_due": -10.0,  # Invalid amount_due
            "purpose": "tuition",
            "term": "one",
            "description": "Payment for tuition"
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount_due", response.data)
        self.assertEqual(response.data["amount_due"], ["Amount must be greater than zero."])

    def test_create_payment_missing_required_fields(self):
        data = {}  # Missing fields
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)
        self.assertIn("student_id", response.data)
        self.assertIn("amount_due", response.data)

    def test_create_payment_read_only_fields(self):
        data = {
            "school_id": self.school.school_id,
            "student_id": self.student.id,
            "amount_due": 150.0,
            "purpose": "tuition",
            "term": "one",
            "description": "Payment for tuition",
            "status": "Paid",  # Attempt to override read-only field
        }
        response = self.client.post(self.payment_url, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotEqual(response.data["data"]["status"], "Paid")  # Ensure read-only field was not overridden
