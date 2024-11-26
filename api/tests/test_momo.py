from django.test import TestCase
from unittest.mock import patch
from api.momo import AirtelMomo, MtnMomo
from django.core.cache import cache


class AirtelMomoTestCase(TestCase):

    @patch('api.momo.make_request')
    def test_authorization(self, mock_make_request):
        mock_response = {
            'access_token': 'test_token',
            'expires_in': 3600,
            'token_type': 'bearer'
        }
        mock_make_request.return_value = mock_response

        airtel_momo = AirtelMomo()
        response = airtel_momo.authorization(
            client_id='test_id', client_secret='test_secret')

        mock_make_request.assert_called_once_with(
            'POST',
            'https://openapiuat.airtel.africa/auth/oauth2/token/',
            headers={'Content-Type': 'application/json', 'Accept': '*/*'},
            payload={'client_id': 'test_id', 'client_secret': 'test_secret',
                     'grant_type': 'client_credentials'}
        )
        self.assertEqual(response, mock_response)

    @patch('api.momo.make_request')
    def test_disburse(self, mock_make_request):
        mock_response = {"status": "success"}
        mock_make_request.return_value = mock_response

        airtel_momo = AirtelMomo()
        response = airtel_momo.disburse(
            pin='test_pin',
            reference='test_ref',
            payee={'msisdn': 'test_msisdn', 'wallet': 'NORMAL'},
            transaction={'id': 'test_id', 'amount': 1000}
        )

        mock_make_request.assert_called_once_with(
            'POST',
            'https://openapiuat.airtel.africa/standard/v3/disbursements/',
            headers={
                'Content-Type': 'application/json',
                'Accept': '*/*',
                'X-Country': 'ZM',
                'X-Currency': 'ZMW',
                'Authorization': 'Bearer UCcp1oe*******xCzki2w',
                'x-signature': 'MGsp*********Ag==',
                'x-key': 'DVZC*******************NM='
            },
            payload={
                "payee": {"msisdn": "75****26", "wallet_type": "SALARY or NORMAL"},
                "reference": "AB***141",
                "pin": "KYJ************Rsa44",
                "transaction": {"amount": 1000, "id": "AB***141", "type": "B2C or B2B"}
            }
        )
        self.assertEqual(response, mock_response)

    @patch('api.momo.make_request')
    def test_get_balance(self, mock_make_request):
        mock_response = {"balance": 1000}
        mock_make_request.return_value = mock_response

        airtel_momo = AirtelMomo()
        response = airtel_momo.get_balance()

        mock_make_request.assert_called_once_with(
            'GET',
            'https://openapiuat.airtel.africa/standard/v1/users/balance/',
            headers={
                'Accept': '*/*',
                'X-Country': 'UG',
                'X-Currency': 'UGX',
                'Authorization': 'Bearer UC*****2w'
            }
        )
        self.assertEqual(response, mock_response)


class MtnMomoTestCase(TestCase):

    def setUp(self):
        self.reference_id = 'test_ref'
        self.transaction_id = 'test_id'
        self.mtn_momo = MtnMomo(self.reference_id)

    @patch('api.momo.make_request')
    def test_request_to_pay(self, mock_make_request):
        mock_response = {"status": "pending"}
        mock_make_request.return_value = mock_response

        response = self.mtn_momo.request_to_pay(
            transaction_id=self.transaction_id, amount="100", payer="test_payer")

        mock_make_request.assert_called_once_with(
            'POST',
            'https://sandbox.momodeveloper.mtn.com/collection/v1_0/requesttopay',
            {
                'X-Reference-Id': self.transaction_id,
                'Ocp-Apim-Subscription-Key': self.mtn_momo.subscription_key,
                'X-Target-Environment': self.mtn_momo.x_target_environment,
                'Authorization': cache.get('mtn_api_token_collection'),
                'Content-Type': 'application/json'
            },
            {
                "amount": "100",
                "currency": 'EUR',
                "externalId": 'lipilaPatron',
                "payer": {"partyIdType": "MSISDN", "partyId": "test_payer"},
                "payerMessage": f"Send money to test_payer",
                "payeeNote": "Lipila gateway"
            }
        )
        self.assertEqual(response, mock_make_request.return_value)

    @patch('api.momo.make_request')
    def test_get_payment_status(self, mock_make_request):
        mock_response = {"status": "success"}
        mock_make_request.return_value = mock_response

        response = self.mtn_momo.get_payment_status(
            transaction_id=self.transaction_id)

        mock_make_request.assert_called_once_with(
            'GET',
            f'https://sandbox.momodeveloper.mtn.com/collection/v1_0/requesttopay/{self.transaction_id}',
            {
                'X-Target-Environment': self.mtn_momo.x_target_environment,
                'Ocp-Apim-Subscription-Key': self.mtn_momo.subscription_key,
                'Authorization': cache.get('mtn_api_token_collection')
            }
        )
        self.assertEqual(response, mock_response)

    @patch('api.momo.make_request')
    def test_get_account_balance(self, mock_make_request):
        # Set up mock response
        mock_response = {"balance": 5000}
        mock_make_request.return_value = mock_response

        # Call the method being tested
        response = self.mtn_momo.get_account_balance()

        # Assert that the mocked request was called with the expected headers
        mock_make_request.assert_called_once_with(
            'GET',
            'https://sandbox.momodeveloper.mtn.com/disbursement/v1_0/account/balance',
            {
                'X-Target-Environment': self.mtn_momo.x_target_environment,
                'Ocp-Apim-Subscription-Key': self.mtn_momo.subscription_key,
                'Authorization': cache.get('mtn_api_token_disbursement',)
            }
        )

        # Assert the response matches the mocked response
        self.assertEqual(response, mock_response)
