from decimal import Decimal
from smartskool.serializers import TransactionSerializer
from smartskool.models import Payment
from django.contrib.auth.models import User
from ..base_test_case import BaseTestCase

class TestTransactionSerializer(BaseTestCase):

    def test_serializer_valid_data_airtel(self):
        data = {
            "payment_number": self.payment.payment_number,
            "amount": Decimal("50.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "AIRTEL",
        }
        serializer = TransactionSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["payment"], self.payment)
        self.assertEqual(serializer.validated_data["url"], "http://localhost:8000/api/v1/transactions/airtel/?transaction=payment")
    
    def test_serializer_valid_data_mtn(self):
        data = {
            "payment_number": self.payment.payment_number,
            "amount": Decimal("50.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "MTN",
        }
        serializer = TransactionSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["payment"], self.payment)
        self.assertEqual(serializer.validated_data["url"], "http://localhost:8000/api/v1/transactions/mtn/?transaction=payment")

    def test_serializer_invalid_payment_number(self):
        data = {
            "payment_number": 99999,
            "amount": Decimal("50.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "MTN",
        }
        serializer = TransactionSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("payment_id", serializer.errors)
        self.assertEqual(serializer.errors["payment_id"][0], "Invalid payment ID.")

    def test_serializer_invalid_amount(self):
        data = {
            "payment_number": self.payment.payment_number,
            "amount": Decimal("-10.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "MTN",
        }
        serializer = TransactionSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("amount", serializer.errors)
        self.assertEqual(serializer.errors["amount"][0], "Amount must be greater than zero.")

    def test_serializer_exceeds_amount_due(self):
        data = {
            "payment_number": self.payment.payment_number,
            "amount": Decimal("150.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "MTN",
        }
        serializer = TransactionSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("amount", serializer.errors)
        self.assertEqual(serializer.errors["amount"][0], "Payment exceeds the amount due.")

    def test_serializer_invalid_wallet_type(self):
        data = {
            "payment_number": self.payment.payment_number,
            "amount": Decimal("50.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "INVALID",
        }
        serializer = TransactionSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("Provider", serializer.errors)
        self.assertEqual(serializer.errors["Provider"][0], "The selected provider is not supported.")

    def test_create_transaction_mtn(self):
        # Mock the API call
        def mock_send_payment_request_to_api(amount, reference, payment_details):
            return {"success": True, "reference": "test_reference"}

        # Patch the function
        import smartskool.serializers
        smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

        data = {
            "payment_number": self.payment.payment_number,
            "amount": Decimal("50.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "MTN",
        }
        serializer = TransactionSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        transaction = serializer.save()

        # Verify transaction details
        self.assertEqual(transaction.payment, self.payment)
        self.assertEqual(transaction.amount, Decimal("50.00"))
        self.assertEqual(transaction.reference, "test_reference")
        self.assertEqual(transaction.status, "SUCCESSFUL")
        self.assertEqual(transaction.payer_msisdn, "260123456789")
        self.assertEqual(transaction.wallet_type, "MTN")    


    def test_create_transaction_airtel(self):
        # Mock the API call
        def mock_send_payment_request_to_api(amount, reference, payment_details):
            return {"success": True, "reference": "test_reference"}

        # Patch the function
        import smartskool.serializers
        smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

        data = {
            "payment_number": self.payment.payment_number,
            "amount": Decimal("50.00"),
            "payer_msisdn": "260123456789",
            "wallet_type": "AIRTEL",
        }
        serializer = TransactionSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        transaction = serializer.save()

        # Verify transaction details
        self.assertEqual(transaction.payment, self.payment)
        self.assertEqual(transaction.amount, Decimal("50.00"))
        self.assertEqual(transaction.reference, "test_reference")
        self.assertEqual(transaction.status, "SUCCESSFUL")
        self.assertEqual(transaction.payer_msisdn, "260123456789")
        self.assertEqual(transaction.wallet_type, "AIRTEL")