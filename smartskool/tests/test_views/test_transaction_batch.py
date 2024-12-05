# from rest_framework import status
# from decimal import Decimal
# from ..base_test_case import MyBaseTestCase


# class BatchTransactionCreateViewTests(MyBaseTestCase):

#     def test_create_transaction_successful(self):
#         # Mock the API call
#         def mock_send_payment_request_to_api(amount, reference, payment_details):
#             return {"success": True, "reference": "test_reference"}

#         # Patch the function
#         import smartskool.serializers
#         smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

#         data = {
#             "payer_details": {
#                 "payer_msisdn": "0123456789",
#                 "wallet_type": "AIRTEL",
#                 "payer": "",
#             },
#             "payment_details": [
#                 {
#                     "payment_number": 123456,
#                     "amount": Decimal("50.00"),
#                 },
#                 {
#                     "payment_number": 654321,
#                     "amount": Decimal("50.00"),
#                 },
#                 {
#                     "payment_number": 789012,
#                     "amount": Decimal("100.00"),
#                 }
#             ]
#         }

#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#         self.assertEqual(response.data["message"],
#                          "Transactions created successfully.")
#         self.assertEqual(str(response.data["total_amount"]), 200.00)
       

#     def test_create_transaction_successful_airtel(self):
#         # Mock the API call
#         def mock_send_payment_request_to_api(amount, reference, payment_details):
#             return {"success": True, "reference": "test_reference"}

#         # Patch the function
#         import smartskool.serializers
#         smartskool.serializers.send_payment_request_to_api = mock_send_payment_request_to_api

#         data = {
#             "payer_details": {
#                 "payer_msisdn": "0123456789",
#                 "wallet_type": "AIRTEL",
#                 "payer": "",
#             },
#             "payment_details": [
#                 {
#                     "payment_number": 123456,
#                     "amount": Decimal("50.00"),
#                 },
#                 {
#                     "payment_number": 654321,
#                     "amount": Decimal("50.00"),
#                 },
#                 {
#                     "payment_number": 789012,
#                     "amount": Decimal("100.00"),
#                 }
#             ]
#         }
#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#         self.assertEqual(response.data["message"],
#                          "Transactions created successfully.")
#         self.assertEqual(str(response.data["total_amount"]), 200.00)

#     def test_create_transaction_invalid_payment_number(self):
#         data = {
#             "payment_number": 99999,
#             "amount": Decimal("50.00"),
#             "payer_msisdn": "0123456789",
#             "wallet_type": "MTN",
#         }
#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertIn("payment_id", response.data)

#     def test_create_transaction_invalid_amount(self):
#         data = {
#             "payment_number": 123456,
#             "amount": Decimal("-10.00"),
#             "payer_msisdn": "0123456789",
#             "wallet_type": "MTN",
#         }
#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertIn("amount", response.data)

#     def test_create_transaction_invalid_msisdn(self):
#         data = {
#             "payment_number": 123456,
#             "amount": Decimal("60.00"),
#             "payer_msisdn": "23456789",
#             "wallet_type": "MTN",
#         }
#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertIn("msisdn", response.data)

#     def test_create_transaction_exceeds_amount_due(self):
#         data = {
#             "payment_number": 123456,
#             "amount": Decimal("190.00"),  # 90 + 20 exceeds 100
#             "payer_msisdn": "0123456789",
#             "wallet_type": "MTN",
#         }
#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertIn("amount", response.data)

#     def test_create_transaction_invalid_wallet_type(self):
#         data = {
#             "payment_number": 123456,
#             "amount": Decimal("50.00"),
#             "payer_msisdn": "0123456789",
#             "wallet_type": "INVALID",
#         }
#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertIn("Provider", response.data)

#     def test_create_transaction_missing_required_fields(self):
#         data = {
#             "amount": Decimal("50.00"),
#             "payer_msisdn": "0123456789",
#         }
#         response = self.client.post(self.transaction_batch_url, data)
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         self.assertIn("payment_number", response.data)
#         self.assertIn("wallet_type", response.data)
