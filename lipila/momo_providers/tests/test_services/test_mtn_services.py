from django.test import TestCase
from unittest.mock import patch
from unittest import skip
from unittest.mock import patch, MagicMock
from lipila.momo_providers.services.mtn import MtnMomo, initialize_mtn_sandbox_and_tokens

class MtnMomoTestCase(TestCase):

    def setUp(self):
        self.reference_id = 'test_ref'
        self.transaction_id = 'test_id'
        self.mtn_momo = MtnMomo()
        self.mtn_momo.subscription_key = "test_sub_key"

    @patch('lipila.momo_providers.services.mtn.redis_client.get')
    @patch('lipila.momo_providers.services.mtn.make_request')
    def test_request_to_pay(self, mock_make_request, mock_redis):
        mock_response = {"status": "pending"}
        mock_make_request.return_value = mock_response
        mock_redis.return_value = 'test_api_token'
        
        response = self.mtn_momo.request_to_pay(
            transaction_id=self.transaction_id, amount="100", payer="test_payer")

        mock_make_request.assert_called_once_with(
            'POST',
            'https://sandbox.momodeveloper.mtn.com/collection/v1_0/requesttopay',
            {
                'X-Reference-Id': self.transaction_id,
                'Ocp-Apim-Subscription-Key': 'test_sub_key',
                'X-Target-Environment': 'sandbox',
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

    @patch('lipila.momo_providers.services.mtn.redis_client.get')
    @patch('lipila.momo_providers.services.mtn.make_request')
    def test_transfer(self, mock_make_request, mock_redis):
        mock_response = {"status": "pending"}
        mock_make_request.return_value = mock_response
        mock_redis.return_value = 'test_api_token'
        
        response = self.mtn_momo.transfer(
            transaction_id=self.transaction_id, amount="100", payee="test_payee")

        mock_make_request.assert_called_once_with(
            'POST',
            'https://sandbox.momodeveloper.mtn.com/disbursement/v1_0/transfer',
            {
                'X-Reference-Id': self.transaction_id,
                'Ocp-Apim-Subscription-Key': 'test_sub_key',
                'X-Target-Environment': 'sandbox',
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

    @patch('lipila.momo_providers.services.mtn.redis_client.get')
    @patch('lipila.momo_providers.services.mtn.make_request')
    def test_get_payment_status(self, mock_make_request, mock_redis):
        mock_response = {"status": "success"}
        mock_make_request.return_value = mock_response
        mock_redis.return_value = 'test_api_token'

        response = self.mtn_momo.get_payment_status(
            transaction_id=self.transaction_id)

        mock_make_request.assert_called_once_with(
            'GET',
            f'https://sandbox.momodeveloper.mtn.com/collection/v1_0/requesttopay/{self.transaction_id}',
            {
                'X-Target-Environment': 'sandbox',
                'Ocp-Apim-Subscription-Key': 'test_sub_key',
                'Authorization': 'test_api_token'
            }
        )
        self.assertEqual(response, mock_response)

    @patch('lipila.momo_providers.services.mtn.redis_client.get')
    @patch('lipila.momo_providers.services.mtn.make_request')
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
                'X-Target-Environment': 'sandbox',
                'Ocp-Apim-Subscription-Key': 'test_sub_key',
                'Authorization': 'test_api_token'
            }
        )

        # Assert the response matches the mocked response
        self.assertEqual(response, mock_response)

class TestInitializeMtnSandboxAndTokens(TestCase):
    @patch("LipilaHub.settings.MTN_COLLECTIONS_KEY", "test_sub_key")
    @patch("LipilaHub.settings.MTN_DISBURSEMENT_KEY", "test_sub_key")
    @patch("lipila.momo_providers.utils.generate_transaction_id")
    @patch("lipila.momo_providers.services.mtn.MtnMomo")
    def test_initialize_mtn_sandbox_success(self, mock_mtn_momo, mock_generate_transaction_id):
        """Test successful initialization of MTN sandboxes and tokens."""
        mock_generate_transaction_id.return_value = "test_transaction_id"
        mock_instance = MagicMock()
        mock_mtn_momo.return_value = mock_instance
        initialize_mtn_sandbox_and_tokens()      
                
        # Assert sandbox provisioning and token retrieval were called
        self.assertTrue(mock_instance.provision_sandbox.called)
        self.assertTrue(mock_instance.get_access_token.called)
        
        # Verify calls for the specific endpoints
        calls = [mock_instance.get_access_token.call_args_list[0][0][0],  # First endpoint
                 mock_instance.get_access_token.call_args_list[1][0][0]]  # Second endpoint
        self.assertIn("collection", calls)
        self.assertIn("disbursement", calls)