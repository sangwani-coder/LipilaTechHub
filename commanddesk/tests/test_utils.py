from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from decimal import Decimal
from commanddesk.utils import (
    calculate_vat,
    request_withdrawal,
    create_transaction,
    total_collected_for_user,
    total_amount_collected_for_user,
    total_withdrawn_for_user,
    total_costs_for_business,
)
User = get_user_model()

class UtilityFunctionsTest(TestCase):
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.today = now().date()

    def test_calculate_vat_forward(self):
        """Test VAT calculation in forward mode."""
        result = calculate_vat(net_amount=Decimal("100.00"), vat_rate=16, mode="forward")
        self.assertEqual(result["net_amount"], Decimal("100.00"))
        self.assertEqual(result["vat_amount"], Decimal("16.00"))
        self.assertEqual(result["total_price"], Decimal("116.00"))

    def test_calculate_vat_reverse(self):
        """Test VAT calculation in reverse mode."""
        result = calculate_vat(total_price=Decimal("116.00"), vat_rate=16, mode="reverse")
        self.assertEqual(result["net_amount"], Decimal("100.00"))
        self.assertEqual(result["vat_amount"], Decimal("16.00"))
        self.assertEqual(result["total_price"], Decimal("116.00"))

    def test_calculate_vat_invalid_mode(self):
        """Test VAT calculation with an invalid mode."""
        with self.assertRaises(ValueError):
            calculate_vat(net_amount=Decimal("100.00"), vat_rate=16, mode="invalid")


    def test_request_withdrawal_insufficient_balance(self):
        """Test requesting a withdrawal with insufficient balance."""
        with self.assertRaises(ValueError):
            request_withdrawal(self.user, "1000.00", "1234567890", "mtn")

    

    def test_create_transaction(self):
        """Test creating a transaction."""
        transaction = create_transaction(
            payee=self.user,
            related_entity=self.transaction1,
            amount=Decimal("50.00"),
            payer_msisdn="1234567890",
            reference="TEST123",
            wallet_type="mtn",
        )
        self.assertEqual(transaction.amount, Decimal("50.00"))
        self.assertEqual(transaction.status, "pending")


    def test_total_collected_for_user(self):
        """Test calculating the total number of successful transactions for a user."""
        total = total_collected_for_user(self.user)
        self.assertEqual(total, 2)  # 2 successful collections

    def test_total_amount_collected_for_user_all(self):
        """Test calculating the total amount of successful transactions for a user (all time)."""
        total_amount = total_amount_collected_for_user(self.user, "all")
        self.assertEqual(total_amount, Decimal("300.00"))  # 100 + 200

    def test_total_amount_collected_for_user_today(self):
        """Test calculating the total amount of successful transactions for a user (today)."""
        total_amount = total_amount_collected_for_user(self.user, "today")
        self.assertEqual(total_amount, Decimal("300.00"))  # 100 + 200

    def test_total_withdrawn_for_user_all(self):
        """Test calculating the total amount withdrawn for a user (all time)."""
        total_amount = total_withdrawn_for_user(self.user, "all")
        self.assertEqual(total_amount, Decimal("50.00"))  # 50 withdrawn

    def test_total_withdrawn_for_user_today(self):
        """Test calculating the total amount withdrawn for a user (today)."""
        total_amount = total_withdrawn_for_user(self.user, "today")
        self.assertEqual(total_amount, Decimal("50.00"))  # 50 withdrawn

    def test_total_costs_for_business(self):
        """Test calculating the total costs for a business."""
        collection_costs, estimated_disbursement_costs, platform_costs = total_costs_for_business(self.user)
        self.assertEqual(collection_costs, Decimal("7.50"))  # 3% of 300
        self.assertEqual(estimated_disbursement_costs, Decimal("5.00"))  # 2% of 300
        self.assertEqual(platform_costs, Decimal("0.20"))  # 2 transactions * 0.10