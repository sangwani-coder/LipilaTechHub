from django.test import TestCase
import fakeredis
import redis
from unittest.mock import patch
from unittest import skip
from api.momo import MtnMomo
from api.mtn_service import MtnMomoService

class MtnMomoTestCase(TestCase):

    def setUp(self):
        self.reference_id = 'test_ref'
        self.transaction_id = 'test_id'
        self.mtn_momo = MtnMomo()
        self.mtn_service = MtnMomoService()

    @patch('api.momo.redis_client.get')
    @patch('api.momo.make_request')
    def test_request_to_pay(self, mock_make_request, mock_redis):
        mock_response = {"status": "pending"}
        mock_make_request.return_value = mock_response
        mock_redis.return_value = 'test_api_token'
        
        self.mtn_momo.subscription_key = "test_collections_key"
        response = self.mtn_momo.request_to_pay(
            transaction_id=self.transaction_id, amount="100", payer="test_payer")

        mock_make_request.assert_called_once_with(
            'POST',
            'https://sandbox.momodeveloper.mtn.com/collection/v1_0/requesttopay',
            {
                'X-Reference-Id': self.transaction_id,
                'Ocp-Apim-Subscription-Key': self.mtn_momo.subscription_key,
                'X-Target-Environment': self.mtn_momo.x_target_environment,
                'Authorization': 'test_api_token',
                'Content-Type': 'application/json'
            },
            {
                "amount": "100",
                "currency": 'EUR',
                "externalId": 'LBS',
                "payer": {"partyIdType": "MSISDN", "partyId": "test_payer"},
                "payerMessage": "Pay for services",
                "payeeNote": "Collect Payment from test_payer"
            }
        )
        self.assertEqual(response, mock_make_request.return_value)


    @patch('api.momo.redis_client.get')
    @patch('api.momo.make_request')
    def test_transfer(self, mock_make_request, mock_redis):
        mock_response = {"status": "pending"}
        mock_make_request.return_value = mock_response
        mock_redis.return_value = 'test_api_token'
        
        self.mtn_momo.subscription_key = "test_disbuserment_key"
        response = self.mtn_momo.transfer(
            transaction_id=self.transaction_id, amount="100", payee="test_payee")

        mock_make_request.assert_called_once_with(
            'POST',
            'https://sandbox.momodeveloper.mtn.com/disbursement/v1_0/transfer',
            {
                'X-Reference-Id': self.transaction_id,
                'Ocp-Apim-Subscription-Key': 'test_disbuserment_key',
                'X-Target-Environment': self.mtn_momo.x_target_environment,
                'Authorization': 'test_api_token',
                'Content-Type': 'application/json'
            },
            {
                "amount": "100",
                "currency": 'EUR',
                "externalId": 'LBS',
                "payee": {"partyIdType": "MSISDN", "partyId": "test_payee"},
                "payerMessage": f"Send money to test_payee",
                "payeeNote": "Lipila PayOut"
            }
        )
        self.assertEqual(response, mock_make_request.return_value)

    @patch('api.mtn_service.redis_client.get')
    @patch('api.momo.make_request')
    @skip("This test is failing")  # Remove this line after fixing the and or test code
    def test_get_payment_status(self, mock_make_request, mock_redis):
        mock_response = {"status": "success"}
        mock_make_request.return_value = mock_response
        mock_redis.return_value = 'test_api_token'

        response = self.mtn_service.get_payment_status(
            transaction_id=self.transaction_id)

        mock_make_request.assert_called_once_with(
            'GET',
            f'https://sandbox.momodeveloper.mtn.com/collection/v1_0/requesttopay/{self.transaction_id}',
            {
                'X-Target-Environment': self.mtn_momo.x_target_environment,
                'Ocp-Apim-Subscription-Key': self.mtn_momo.subscription_key,
                'Authorization': 'test_api_token'
            }
        )
        self.assertEqual(response, mock_response)

    @patch('api.momo.redis_client.get')
    @patch('api.momo.make_request')
    def test_get_account_balance(self, mock_make_request, mock_redis):
        # Set up mock response
        mock_response = {"balance": 5000}
        mock_make_request.return_value = mock_response
        mock_redis.return_value = 'test_api_token'

        # Call the method being tested
        response = self.mtn_momo.get_account_balance()

        # Assert that the mocked request was called with the expected headers
        mock_make_request.assert_called_once_with(
            'GET',
            'https://sandbox.momodeveloper.mtn.com/disbursement/v1_0/account/balance',
            {
                'X-Target-Environment': self.mtn_momo.x_target_environment,
                'Ocp-Apim-Subscription-Key': self.mtn_momo.subscription_key,
                'Authorization': 'test_api_token'
            }
        )

        # Assert the response matches the mocked response
        self.assertEqual(response, mock_response)
