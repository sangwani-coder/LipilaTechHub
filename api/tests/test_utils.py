from unittest import TestCase
from unittest.mock import patch, Mock
from requests.exceptions import HTTPError
from django.contrib.auth.models import User
from uuid import UUID
import base64

from api.utils import make_request
from api.utils import generate_transaction_id
from api.utils import get_api_user
from api.utils import basic_auth
from api.utils import _validate_details
from api.utils import is_payment_details_valid
from api.utils import is_deposit_details_valid


class TestMakeRequest(TestCase):
    
    @patch('requests.request')
    def test_make_request_success(self, mock_request):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True}
        mock_request.return_value = mock_response
        
        response = make_request('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, payload={'key': 'value'})
        self.assertEqual(response.status_code, 200)
        mock_request.assert_called_once_with('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, data='{"key": "value"}')

    @patch('requests.request')
    def test_make_request_http_error(self, mock_request):
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.raise_for_status.side_effect = HTTPError('Bad Request')
        mock_request.return_value = mock_response
        
        response = make_request('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, payload={'key': 'value'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {'reason': 'Bad Request'})

    @patch('requests.request')
    def test_make_request_generic_error(self, mock_request):
        mock_request.side_effect = Exception('Generic Error')
        
        response = make_request('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, payload={'key': 'value'})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.data, {'reason': 'Generic Error'})


class TestGetApiUser(TestCase):
    
    def test_get_api_user_success(self):
        user = User.objects.create(username='test_user')
        found_user = get_api_user('test_user')
        self.assertEqual(found_user, user)
    
    def test_get_api_user_not_found(self):
        response = get_api_user('non_existent_user')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data, {"error": "api user not found"})


class TestGenerateTransactionId(TestCase):
    
    def test_generate_transaction_id(self):
        transaction_id = generate_transaction_id()
        self.assertTrue(isinstance(UUID(transaction_id), UUID))  # Ensure it's a valid UUID


class TestBasicAuth(TestCase):
    
    def test_basic_auth(self):
        token = basic_auth('user', 'pass')
        expected_token = 'Basic ' + base64.b64encode(b'user:pass').decode('ascii')
        self.assertEqual(token, expected_token)


class TestValidateDetails(TestCase):

    def test_validate_details_success(self):
        details = _validate_details(['amount', 'payer', 'reference'], '100', '123456789', 'test_ref')
        self.assertEqual(details, {'amount': '100', 'payer': '123456789', 'reference': 'test_ref'})

    def test_validate_details_invalid_amount(self):
        with self.assertRaises(ValueError):
            _validate_details(['amount', 'payer', 'reference'], '5', '123456789', 'test_ref')

    def test_validate_details_invalid_payer_length(self):
        with self.assertRaises(ValueError):
            _validate_details(['amount', 'payer', 'reference'], '100', '123', 'test_ref')

    def test_validate_details_invalid_reference(self):
        with self.assertRaises(ValueError):
            _validate_details(['amount', 'payer', 'reference'], '100', '123456789', 'test ref')

    def test_validate_details_missing_arguments(self):
        with self.assertRaises(ValueError):
            _validate_details(['amount', 'payer', 'reference'], '100')


class TestIsPaymentDetailsValid(TestCase):

    def test_is_payment_details_valid_success(self):
        self.assertTrue(is_payment_details_valid('100', '123456789', 'test_ref'))

    def test_is_payment_details_valid_invalid(self):
        with self.assertRaises(ValueError):
            is_payment_details_valid('5', '123', 'test ref')


class TestIsDepositDetailsValid(TestCase):

    def test_is_deposit_details_valid_success(self):
        self.assertTrue(is_deposit_details_valid('100', '123456789', 'test_ref'))

    def test_is_deposit_details_valid_invalid(self):
        with self.assertRaises(ValueError):
            is_deposit_details_valid('5', '123', 'test ref')
