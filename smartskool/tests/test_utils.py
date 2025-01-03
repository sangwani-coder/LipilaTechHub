from django.test import TestCase
from smartskool.models import PrimaryPayment, Transaction, School, User
from smartskool.utils import calculate_total_outstanding_amount

class OutstandingAmountTestCase(TestCase):
    def setUp(self):
        # Create a school
        user = User.objects.create_user(username='test_user')
        self.school = School.objects.create(school_name='Test School', owner=user)

        # Create payments and transactions
        self.payment1 = PrimaryPayment.objects.create(school=self.school, amount_due=100)
        self.payment2 = PrimaryPayment.objects.create(school=self.school, amount_due=200)

        Transaction.objects.create(payment=self.payment1, amount=50)
        Transaction.objects.create(payment=self.payment2, amount=150)

    def test_fully_paid_payment(self):
        # Create a fully paid payment
        Transaction.objects.create(payment=self.payment1, amount=50)
        Transaction.objects.create(payment=self.payment2, amount=50)

        total_outstanding = calculate_total_outstanding_amount(self.school)
        self.assertEqual(int(total_outstanding), 0)

    def test_partially_paid_payment(self):
        total_outstanding = calculate_total_outstanding_amount(self.school)
        self.assertEqual(int(total_outstanding), 100)

    def test_unpaid_payment(self):
        # Delete all transactions for payment1
        Transaction.objects.filter(payment=self.payment1).delete()

        total_outstanding = calculate_total_outstanding_amount(self.school)
        self.assertEqual(int(total_outstanding), 150)

    def test_no_payments_created(self):
        PrimaryPayment.objects.all().delete()
        total_outstanding = calculate_total_outstanding_amount(self.school)
        self.assertEqual(int(total_outstanding), 0)

    def test_no_payments_made(self):
        PrimaryPayment.objects.all().delete()
        PrimaryPayment.objects.create(school=self.school, amount_due=300)
        total_outstanding = calculate_total_outstanding_amount(self.school)
        self.assertEqual(int(total_outstanding), 300)