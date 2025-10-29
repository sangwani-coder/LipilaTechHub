from django.test import TestCase
from unittest.mock import patch, Mock
from requests.exceptions import HTTPError
from uuid import UUID
import base64
from lipila.momo_providers import utils
from django.contrib.auth import get_user_model
User = get_user_model()


class TestGenerateReference(TestCase):
    
    def test_reference_format(self):
        """Test that the reference number is in the correct format."""
        reference = utils.generate_reference()
        self.assertRegex(reference, r'^[A-Z]{2}\d{6}$', "Reference does not match the expected format.")
    
    @patch('random.choices')
    def test_reference_content(self, mock_choices):
        """Test that the reference uses the correct characters and digits."""
        mock_choices.side_effect = [
            ['A', 'B'],  # Mock prefix
            ['1', '2', '3', '4', '5', '6']  # Mock digits
        ]
        reference = utils.generate_reference()
        self.assertEqual(reference, "AB123456", "Reference does not match mocked data.")

    def test_reference_uniqueness(self):
        """Test that multiple generated references are unique."""
        references = {utils.generate_reference() for _ in range(1000)}
        self.assertEqual(len(references), 1000, "Generated references are not unique.")


class TestMakeRequest(TestCase):
    
    @patch('requests.request')
    def test_make_request_success(self, mock_request):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True}
        mock_request.return_value = mock_response
        
        response = utils.make_request('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, payload={'key': 'value'})
        self.assertEqual(response.status_code, 200)
        mock_request.assert_called_once_with('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, data='{"key": "value"}')

    @patch('requests.request')
    def test_make_request_http_error(self, mock_request):
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.raise_for_status.side_effect = HTTPError('Bad Request')
        mock_request.return_value = mock_response
        
        response = utils.make_request('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, payload={'key': 'value'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {'reason': 'Bad Request'})

    @patch('requests.request')
    def test_make_request_generic_error(self, mock_request):
        mock_request.side_effect = Exception('Generic Error')
        
        response = utils.make_request('POST', 'http://example.com', headers={'Content-Type': 'application/json'}, payload={'key': 'value'})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.data, {'reason': 'Generic Error'})


class TestGenerateCollectionId(TestCase):
    
    def test_generate_transaction_id(self):
        transaction_id = utils.generate_transaction_id()
        self.assertTrue(isinstance(UUID(transaction_id), UUID))  # Ensure it's a valid UUID


class TestBasicAuth(TestCase):
    
    def test_basic_auth(self):
        token = utils.basic_auth('user', 'pass')
        expected_token = 'Basic ' + base64.b64encode(b'user:pass').decode('ascii')
        self.assertEqual(token, expected_token)


class TestValidateDetails(TestCase):

    def test_validate_details_success(self):
        details = utils._validate_details(['amount', 'payer', 'reference'], '100', '123456789', 'test_ref')
        self.assertEqual(details, {'amount': '100', 'payer': '123456789', 'reference': 'test_ref'})

    def test_validate_details_invalid_amount(self):
        with self.assertRaises(ValueError):
            utils._validate_details(['amount', 'payer', 'reference'], '5', '123456789', 'test_ref')

    def test_validate_details_invalid_payer_length(self):
        with self.assertRaises(ValueError):
            utils._validate_details(['amount', 'payer', 'reference'], '100', '123', 'test_ref')

    def test_validate_details_missing_arguments(self):
        with self.assertRaises(ValueError):
            utils._validate_details(['amount', 'payer', 'reference'], '100')


class TestIsPaymentDetailsValid(TestCase):

    def test_is_payment_details_valid_success(self):
        self.assertTrue(utils.is_payment_details_valid('100', '123456789', 'test_ref'))

    def test_is_payment_details_valid_invalid(self):
        with self.assertRaises(ValueError):
            utils.is_payment_details_valid('5', '123', 'test ref')


class TestIsDepositDetailsValid(TestCase):

    def test_is_deposit_details_valid_success(self):
        self.assertTrue(utils.is_deposit_details_valid('100', '123456789', 'test_ref'))

    def test_is_deposit_details_valid_invalid(self):
        with self.assertRaises(ValueError):
            utils.is_deposit_details_valid('5', '123', 'test ref')
