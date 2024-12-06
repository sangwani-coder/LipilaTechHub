from rest_framework import status
from decimal import Decimal
from ..base_test_case import MyBaseTestCase


class BatchTransactionCreateViewTests(MyBaseTestCase):

    def test_create_transaction_successful_batch(self):
        # Mock the API call
        def mock_send_payment_request_to_api(amount, reference, payment_details):
            return {"success": True, "reference": "test_reference"}

        # Patch the function
        import smartskool.serializers
        smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "0123456789",
                "wallet_type": "MTN",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123400,
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123401,
                    "amount": Decimal("100.00"),
                }
            ]
        }

        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["message"],
                         "Transactions created successfully.")
        self.assertEqual(response.data["Total_paid"], 200.00)
       
    def test_create_transaction_successful_single(self):

        # Mock the API call
        def mock_send_payment_request_to_api(amount, reference, payment_details):
            return {"success": True, "reference": "test_reference"}

        # Patch the function
        import smartskool.serializers
        smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "0123456789",
                "wallet_type": "MTN",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("50.00"),
                }
            ]
        }

        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["message"],
                         "Transactions created successfully.")
        self.assertEqual(response.data["Total_paid"], 50.00)

    def test_create_transaction_successful_agent(self):
        # Mock the API call
        def mock_send_payment_request_to_api(amount, reference, payment_details):
            return {"success": True, "reference": "test_reference"}

        # Patch the function
        import smartskool.serializers
        smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "0123456789",
                "wallet_type": "MTN",
                "payer": 'agent',
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("50.00"),
                }
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["message"],
                         "Transactions created successfully.")
        self.assertEqual(response.data["Total_paid"], 50.00)

    def test_create_transaction_invalid_payer(self):
        # Mock the API call
        def mock_send_payment_request_to_api(amount, reference, payment_details):
            return {"success": True, "reference": "test_reference"}

        # Patch the function
        import smartskool.serializers
        smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "0123456789",
                "wallet_type": "MTN",
                "payer": 'agents',
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("50.00"),
                }
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("payer", response.data)
        

    def test_create_transaction_missing_transaction_id(self):
        # Mock the API call
        def mock_send_payment_request_to_api(amount, reference, payment_details):
            return {"success": True, "reference": "test_reference"}

        # Patch the function
        import smartskool.serializers
        smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

        data = {
            "payer_details": {
                "payer_msisdn": "0123456789",
                "wallet_type": "AIRTEL",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123400,
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123401,
                    "amount": Decimal("100.00"),
                }
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("transaction_id", response.data)
        

    def test_create_transaction_no_payer_payment_details(self):
        data = {
            "transaction_id":12342,
            "payment_number": 99999,
            "amount": Decimal("50.00"),
            "payer_msisdn": "0123456789",
            "wallet_type": "MTN",
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("payer_details", response.data)
        self.assertIn("payment_details", response.data)

    def test_create_transaction_no_payer_msisdn(self):
        data = {
            "transaction_id": "000000",
            "payer_details": {
                "wallet_type": "MTN",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123400,
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123401,
                    "amount": Decimal("100.00"),
                }
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("payer_details", response.data)

    def test_create_transaction_no_payment_number(self):
        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "0123456789",
                "wallet_type": "MTN",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": '',
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123400,
                    "amount": Decimal("50.00"),
                },
                {
                    "payment_number": 123401,
                    "amount": Decimal("100.00"),
                }
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("payment_number", response.data)
        

    def test_create_transaction_invalid_msisdn(self):
        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "3456789",
                "wallet_type": "MTN",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("50.00"),
                }
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("msisdn", response.data)

    def test_create_transaction_exceeds_amount_due(self):
        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "3456789090",
                "wallet_type": "MTN",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("20.00"),
                },
                {
                    "payment_number": 123400,
                    "amount": Decimal("520.00"),
                },
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount", response.data)

    def test_create_transaction_invalid_wallet_type(self):
        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "3456789090",
                "wallet_type": "INVALID",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("20.00"),
                },
                {
                    "payment_number": 123400,
                    "amount": Decimal("50.00"),
                },
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("wallet_type", response.data)

    def test_create_transaction_missing_required_fields(self):
        data = {
            "transaction_id": "000000",
            "payer_details": {
                "payer_msisdn": "3456789090",
                "payer": self.user.pk,
            },
            "payment_details": [
                {
                    "payment_number": 123456,
                    "amount": Decimal("20.00"),
                },
                {
                    "payment_number": 123400,
                    "amount": Decimal("50.00"),
                },
            ]
        }
        response = self.client.post(self.transaction_batch_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("wallet_type", response.data)
