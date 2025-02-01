from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from smartskool.models import PrimaryPayment,  School, PrimaryStudent, Sponsor
from CommandDesk.models import Transaction, User
from django.urls import reverse

class PaymentHistoryTests(APITestCase):
    def setUp(self):
        # Create test data
        self.url = "http://localhost:8000/smartskool/transaction/history"
        self.school_user = User.objects.create_user(username="test_user", password="2609992992")
        self.sponsor_user = User.objects.create_user(username="sponsor", password="2609992992")
        self.school = School.objects.create(school_name="Test School", school_address="123 Street", school_id=123400,
                                            school_phone="1234567890", school_email="school@example.com", owner=self.school_user)
        self.sponsor = Sponsor.objects.create(user=self.sponsor_user, school=self.school, role="sponsor")
        self.sponsor2 = Sponsor.objects.create(user=self.school_user, school=self.school, role="sponsor")

        self.student = PrimaryStudent.objects.create(
            first_name="John", last_name="Doe", school=self.school, sponsor=self.sponsor, student_id=120033
        )
        
        
        self.payment1 = PrimaryPayment.objects.create(
            payment_number=123456,
            school=self.school,
            student=self.student,
            amount_due=Decimal("200.00"),
            purpose="tuition",
            term="one",
            description="Tuition for Term 1",
        )
        self.payment2 = PrimaryPayment.objects.create(
            payment_number=654321,
            school=self.school,
            student=self.student,
            amount_due=Decimal("300.00"),
            purpose="pta",
            term="two",
            description="PTA fees for Term 2",
        )

        self.transaction1 = Transaction.objects.create(
            payment=self.payment1,
            amount=Decimal("50.00"),
            reference="REF123",
            payer_msisdn="2609992992",
            wallet_type="MTN",
            status="successful",
            payer=self.sponsor.user.username,
        )
        self.transaction2 = Transaction.objects.create(
            payment=self.payment2,
            amount=Decimal("100.00"),
            reference="REF456",
            payer_msisdn="2609992992",
            wallet_type="AIRTEL",
            status="successful",
            payer='agent',
        )

    def test_retrieve_payment_history_by_payer(self):
        """Test retrieving payment history by payer (sponsor)."""
        response = self.client.get(f"{self.url}?sponsor-id={self.sponsor.user.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        payment = PrimaryPayment.objects.get(pk=response.data[0]["payment"])
        self.assertEqual(payment.payment_number, self.payment1.payment_number)

    def test_retrieve_payment_history_by_school(self):
        """Test retrieving payment history by school."""
        response = self.client.get(f"{self.url}?school-id={self.school.school_id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        payment = PrimaryPayment.objects.get(pk=response.data[0]["payment"])
        self.assertEqual(payment.payment_number, 123456)
        self.assertEqual(payment.student.sponsor, self.sponsor)
        self.assertEqual(payment.school, self.school)

    def test_retrieve_payment_history_by_student(self):
        """Test retrieving payment history by student."""
        response = self.client.get(f"{self.url}?student-id={self.student.student_id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertIn("payment", response.data[0])
        self.assertEqual(response.data[0]["payment"], 1)
        payment = PrimaryPayment.objects.get(pk=response.data[1]["payment"])
        self.assertEqual(payment.payment_number, 654321)
        self.assertNotEqual(payment.student.sponsor, 'agent')
        self.assertEqual(payment.school, self.school)

    def test_retrieve_payment_history_no_results(self):
        """Test retrieving payment history with no matching results."""
        response = self.client.get(f"{self.url}?sponsor-id={self.sponsor2.user.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_retrieve_payment_history_invalid_filter(self):
        """Test retrieving payment history with an invalid filter."""
        response = self.client.get(f"{self.url}?invalid_field=some_value")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
