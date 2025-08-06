from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from decimal import Decimal
from commanddesk.models import Transaction
from commanddesk.utils import (
    calculate_vat,
    request_withdrawal,
    process_withdrawal,
    create_transaction,
    update_transaction_status,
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

        # Create test transactions
        self.transaction1 = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("100.00"),
            transaction_type="collection",
            status="successful",
            created_on=now(),
            reference='123'
        )
        self.transaction2 = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("200.00"),
            transaction_type="collection",
            status="successful",
            created_on=now(),
            reference='124' 
        )
        self.transaction3 = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("50.00"),
            transaction_type="withdrawal",
            status="successful",
            created_on=now(),
            reference='125'
        )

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

    def test_request_withdrawal_sufficient_balance(self):
        """Test requesting a withdrawal with sufficient balance."""
        # Add sufficient balance
        Transaction.objects.create(
            owner=self.user,
            amount=Decimal("500.00"),
            transaction_type="collection",
            status="successful",
        )
        withdrawal = request_withdrawal(self.user, "100.00", "1234567890", "mtn")
        self.assertEqual(withdrawal.transaction_type, "withdrawal")
        self.assertEqual(withdrawal.status, "pending")

    def test_request_withdrawal_insufficient_balance(self):
        """Test requesting a withdrawal with insufficient balance."""
        with self.assertRaises(ValueError):
            request_withdrawal(self.user, "1000.00", "1234567890", "mtn")

    def test_process_withdrawal_sufficient_balance(self):
        """Test processing a withdrawal with sufficient balance."""
        withdrawal = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("100.00"),
            transaction_type="withdrawal",
            status="pending",
        )
        success, message = process_withdrawal(withdrawal)
        self.assertTrue(success)
        self.assertEqual(message, "Sufficient Balance")

    def test_process_withdrawal_insufficient_balance(self):
        """Test processing a withdrawal with insufficient balance."""
        withdrawal = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("1000.00"),
            transaction_type="withdrawal",
            status="pending",
        )
        success, message = process_withdrawal(withdrawal)
        self.assertFalse(success)
        self.assertEqual(message, "Insufficient balance.")

    def test_process_withdrawal_not_pending(self):
        """Test processing a withdrawal that is not pending."""
        withdrawal = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("100.00"),
            transaction_type="withdrawal",
            status="successful",
        )
        success, message = process_withdrawal(withdrawal)
        self.assertFalse(success)
        self.assertEqual(message, "Only pending withdrawals can be processed.")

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

    def test_update_transaction_status_successful(self):
        """Test updating a transaction status to successful."""
        transaction = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("100.00"),
            transaction_type="collection",
            status="pending",
            reference="TEST123",
        )
        success, message = update_transaction_status("TEST123", "SUCCESSFUL")
        self.assertTrue(success)
        self.assertEqual(message, "Transaction updated successfully.")
        transaction.refresh_from_db()
        self.assertEqual(transaction.status, "successful")

    def test_update_transaction_status_failed(self):
        """Test updating a transaction status to failed."""
        transaction = Transaction.objects.create(
            owner=self.user,
            amount=Decimal("100.00"),
            transaction_type="collection",
            status="pending",
            reference="TEST123",
        )
        success, message = update_transaction_status("TEST123", "FAILED")
        self.assertTrue(success)
        self.assertEqual(message, "Transaction updated successfully.")
        transaction.refresh_from_db()
        self.assertEqual(transaction.status, "failed")

    def test_update_transaction_status_not_found(self):
        """Test updating a transaction status for a non-existent transaction."""
        success, message = update_transaction_status("INVALIDREF", "SUCCESSFUL")
        self.assertFalse(success)
        self.assertEqual(message, "Transaction with reference INVALIDREF not found.")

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