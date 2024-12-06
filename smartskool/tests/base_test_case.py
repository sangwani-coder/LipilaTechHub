from rest_framework.test import APITestCase
from django.contrib.auth.models import User
from django.urls import reverse
from smartskool.models import School, UserSchool, Student, Payment
from decimal import Decimal


class MyBaseTestCase(APITestCase):
    def setUp(self):
        self.Base_url = 'http://localhost:8000/smartskool/'
        self.signup_school_url = reverse('smartskool:signup_school')
        self.signup_users_url = reverse('smartskool:signup_user')
        self.transaction_url = reverse('smartskool:create_transaction')
        self.transaction_batch_url = reverse('smartskool:create_batch_transaction')
        self.payment_url = reverse("smartskool:create_payment")
        self.valid_school_data = {
            'username': ' test_user',
            'password': 'test_pass',
            'school_email': 'test@email.com',
            'school_name': 'test_school',
            'school_address': 'test_address',
            'school_phone': 'test_phone'
        }

        self.invalid_school_data_username = {
            'password': 'test_pass',
            'school_email': 'test@email.com',
            'school_name': 'test_school',
            'school_address': 'test_address',
            'school_phone': 'test_phone'
        }

        self.invalid_school_data_email = {
            'username': ' test_user',
            'password': 'test_pass',
            'school_name': 'test_school',
            'school_address': 'test_address',
            'school_phone': 'test_phone'
        }

        self.duplicate_sch_email_data = {
            'username': ' test_user',
            'password': 'test_pass',
            'school_email': 'testuser@example.com',
            'school_name': 'test_school',
            'school_address': 'test_address',
            'school_phone': 'test_phone'
        }

        self.duplicate_username_data = {
            'username': ' testuser',
            'password': 'test_pass',
            'school_email': 'testuser@example.com',
            'school_name': 'test_school',
            'school_address': 'test_address',
            'school_phone': 'test_phone'
        }

        self.duplicate_school_data = {
            'username': ' test_school',
            'password': 'test_pass',
            'school_email': 'sch@example.com',
            'school_name': 'Test School',
            'school_address': 'test_address',
            'school_phone': 'test_phone'
        }

        self.valid_teacher_data = {
            'username': ' test_teacher',
            'password': 'test_pass',
            'school_id': 123400,
            'email': 'tr@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': ' teacher',
        }

        self.teacher_data_duplicate_username = {
            'username': ' testuser',
            'password': 'test_pass',
            'school_id': '100000',
            'email': 'tr@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': ' teacher',
        }

        self.teacher_data_missing_role = {
            'username': ' test_teacher',
            'password': 'test_pass',
            'school_id': '100000',
            'email': 'tr@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
        }

        self.teacher_data_missing_email = {
            'username': ' test_teacher',
            'password': 'test_pass',
            'school_id': '100000',
            'school_address': 'test_address',
            'school_phone': 'test_phone',
            'role': ' teacher'
        }

        self.teacher_data_missing_username = {
            'password': 'test_pass',
            'school_id': '100000',
            'email': 'tr@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': ' teacher'
        }

        self.sponsor_data_duplicate_email = {
            'username': ' test_sponsor',
            'password': 'test_pass',
            'school_id': '100000',
            'email': 'testuser@example.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': ' sponsor',
        }

        self.sponsor_data_invalid_school_id = {
            'username': ' test_teacher',
            'password': 'test_pass',
            'school_id': '67282khd',
            'email': 'tr@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': ' sponsor'
        }

        self.valid_sponsor_data = {
            'username': ' test_sponsor',
            'password': 'test_pass',
            'school_id': 123400,
            'email': 'sp@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': 'sponsor'
        }

        self.invalid_sponsor_data_school_missing = {
            'username': ' test_sponsor',
            'password': 'test_pass',
            'school_id': 100000,
            'email': 'sp@email.com',
            'address': 'test_address',
            'phone': 'test_phone',
            'role': 'sponsor'
        }
        self.user = User.objects.create_user(
            username="testuser", password="password123", email="testuser@example.com")
        self.school = School.objects.create(school_name="Test School", school_address="123 Street", school_id=123400,
                                            school_phone="1234567890", school_email="school@example.com", owner=self.user)
        self.sponsor = UserSchool.objects.create(
            school=self.school,
            user=self.user,
            role="sponsor"
        )
        self.student = Student.objects.create(
            first_name='test1',
            last_name='test1',
            date_of_birth='2020-10-10',
            school=self.school
        )
        self.payment = Payment.objects.create(
            school=self.school,
            student=self.student,
            payment_number=123456,
            description="Test Payment",
            amount_due=Decimal("500.00"),
        )
        self.payment1 = Payment.objects.create(
            school=self.school,
            student=self.student,
            payment_number=123400,
            description="Test Payment",
            amount_due=Decimal("150.00"),
        )
        self.payment2 = Payment.objects.create(
            school=self.school,
            student=self.student,
            payment_number=123401,
            description="Test Payment",
            amount_due=Decimal("100.00"),
        )
