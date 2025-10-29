from django.test import TestCase
from unittest.mock import patch
from lipila.momo_providers.services.airtel import AirtelMomo


class AirtelMomoTestCase(TestCase):

    @patch('lipila.momo_providers.services.airtel.make_request')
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

    @patch('lipila.momo_providers.services.airtel.make_request')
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

    @patch('lipila.momo_providers.services.airtel.make_request')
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
