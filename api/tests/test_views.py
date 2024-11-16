from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch
from api.models import PaymentRequest, DisbursementRequest
from django.contrib.auth.models import User

class MtnTransactionRequestViewSetTests(APITestCase):
    def setUp(self):
        self.payment_url = reverse('mtn-transactions-list')
        self.api_user = User.objects.create_user(username="test_user", email="test@io.com")
        self.valid_payment_data = {
            'api_user': self.api_user.pk,
            'wallet_type': 'MTN',
            'amount': 100,
            'reference': 'random',
            'transaction_id': 'txn123',
            'payer': '0966554433'
        }
        self.valid_disbursement_data = {
            'api_user': self.api_user.pk,
            'wallet_type': 'MTN',
            'reference': 'deposit',
            'amount': '100',
            'transaction_id': 'txn456',
            'payee': '0966554433'
        }

    @patch('api.views.MtnMomo.request_to_pay')
    @patch('api.views.MtnMomo.get_payment_status')
    def test_create_payment_request_success(self, mock_get_status, mock_request_to_pay):
        """Test successful creation of a payment request with MTN API response."""
        # Mocking MTN API responses
        mock_request_to_pay.return_value.status_code = 202
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {'status': 'SUCCESSFUL'}

        response = self.client.post(self.payment_url, self.valid_payment_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PaymentRequest.objects.get(transaction_id='txn123').status, 'SUCCESS')

    @patch('api.views.MtnMomo.transfer')
    @patch('api.views.MtnMomo.get_transaction_status')
    def test_create_disbursement_request_success(self, mock_get_status, mock_transfer):
        """Test successful creation of a disbursement request with MTN API response."""
        # Mocking MTN API responses
        mock_transfer.return_value.status_code = 202
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {'status': 'SUCCESSFUL'}

        response = self.client.post(self.payment_url + '?type=disbursement', self.valid_disbursement_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(DisbursementRequest.objects.get(transaction_id='txn456').status, 'SUCCESSFUL')

    @patch('api.views.MtnMomo.get_payment_status')
    def test_retrieve_payment_status(self, mock_get_status):
        """Test retrieval of payment status."""
        # Create a payment transaction for retrieval
        payment = PaymentRequest.objects.create(amount=100, transaction_id='txn123', payer='0966443322', status='FAILED')
        
        # Mock MTN API response
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {'status': 'FAILED'}

        response = self.client.get(self.payment_url + f'?transaction_id={payment.transaction_id}&type=payment')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'FAILED')

    @patch('api.views.MtnMomo.get_transaction_status')
    def test_retrieve_disbursement_status(self, mock_get_status):
        """Test retrieval of disbursement status."""
        # Create a disbursement transaction for retrieval
        disbursement = DisbursementRequest.objects.create(amount=100, transaction_id='txn456', payee='payee_msisdn', status='SUCCESSFUL')
        
        # Mock MTN API response
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {'status': 'SUCCESSFUL'}

        response = self.client.get(self.payment_url + f'?transaction_id={disbursement.transaction_id}&type=disbursement')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        disbursement.refresh_from_db()
        self.assertEqual(disbursement.status, 'SUCCESSFUL')

    def test_retrieve_invalid_transaction(self):
        """Test retrieval with an invalid transaction ID."""
        response = self.client.get(self.payment_url + '?transaction_id=invalid_id&type=payment')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
