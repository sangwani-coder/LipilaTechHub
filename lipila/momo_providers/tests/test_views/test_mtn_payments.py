from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch
from lipila.models import Collection, Disbursement
from django.contrib.auth import get_user_model
User = get_user_model()


class MtnDisbursementTests(APITestCase):
    def setUp(self):
        self.payment_url = reverse('lipila:mtn-transactions-list')
        self.api_user = User.objects.create_user(
            username="test_user", email="test@io.com")
       
        self.valid_disbursement_data = {
            'api_user': self.api_user.pk,
            'wallet_type': 'mtn',
            'reference': 'deposit',
            'amount': '100',
            'user_reference_id': 'txn456',
            'payee': '0966554433'
        }

    @patch('lipila.momo_services.services.generate_transaction_id')
    @patch('lipila.momo_services.services.MtnMomo.transfer')
    def test_create_disbursement_request_success(self, mock_transfer, mock_transaction_id):
        """Test successful creation of a disbursement request with MTN API response."""
        # Mocking MTN API responses
        mock_transfer.return_value.status_code = 202
        mock_transaction_id.return_value = 'txn456'
       
        response = self.client.post(
            self.payment_url + '?transaction=disbursement', self.valid_disbursement_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Disbursement.objects.get(
            transaction_id='txn456').status, 'pending')

    @patch('lipila.momo_services.services.generate_transaction_id')
    @patch('lipila.momo_services.services.MtnMomo.transfer')
    def test_create_disbursement_request_failed(self, mock_transfer, mock_transaction_id):
        """Test badrequest of a disbursement request"""
        # Mocking MTN API responses
        mock_transfer.return_value.status_code = 202
        mock_transaction_id.return_value = 'txn456'
       
        response = self.client.post(
            self.payment_url + '?transaction=disbursements', self.valid_disbursement_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        

    @patch('lipila.momo_services.services.MtnMomo.get_transaction_status')
    def test_retrieve_disbursement_status_success(self, mock_get_status):
        """Test retrieval of disbursement status."""
        # Create a disbursement transaction for retrieval
        disbursement = Disbursement.objects.create(
            amount=100, transaction_id='txn456', payee='payee_msisdn')

        # Mock MTN API response
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {
            'status': 'successful'}

        response = self.client.get(
            self.payment_url + f'?transaction_id={disbursement.transaction_id}&transaction=disbursement')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        disbursement.refresh_from_db()
        self.assertEqual(disbursement.status, 'successful')

    @patch('lipila.momo_services.services.MtnMomo.get_transaction_status')
    def test_retrieve_disbursement_status_failed(self, mock_get_status):
        """Test retrieval of disbursement status."""
        # Create a disbursement transaction for retrieval
        disbursement = Disbursement.objects.create(
            amount=100, transaction_id='txn456', payee='payee_msisdn', status='processing')

        # Mock MTN API response
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {
            'status': 'failed'}

        response = self.client.get(
            self.payment_url + f'?transaction_id={disbursement.transaction_id}&transaction=disbursement')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        disbursement.refresh_from_db()
        self.assertEqual(disbursement.status, 'failed')


    def test_retrieve_invalid_transaction(self):
        """Test retrieval with an invalid transaction ID."""
        disbursement = Disbursement.objects.create(
            amount=100, transaction_id='txn456', payee='payee_msisdn', status='processing')
        response = self.client.get(
            self.payment_url + '?transaction_id=invalid_id&transaction=disbursement')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_retrieve_transaction_with_no_transactions(self):
        """Test retrieval with no transactions."""
        response = self.client.get(
            self.payment_url + '?transaction_id=invalid&transaction=disbursement')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class MtnCollectionTests(APITestCase):
    def setUp(self):
        self.payment_url = reverse('lipila:mtn-transactions-list')
        self.api_user = User.objects.create_user(
            username="test_user", email="test@io.com")
        self.valid_payment_data = {
            'api_user': self.api_user.pk,
            'wallet_type': 'mtn',
            'amount': 100,
            'reference': 'random',
            'user_reference_id': 'txn123',
            'payer': '0966554433'
        }
                
    @patch('lipila.momo_services.services.generate_transaction_id')
    @patch('lipila.momo_services.services.MtnMomo.request_to_pay')
    def test_create_payment_request_success(self, mock_request_to_pay, mock_transaction_id):
        """Test successful creation of a payment request with MTN API response."""
        # Mocking MTN API responses
        mock_request_to_pay.return_value.status_code = 202
        mock_transaction_id.return_value = 'txn123'
        
        response = self.client.post(
            self.payment_url + '?transaction=payment', self.valid_payment_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Collection.objects.get(
            transaction_id='txn123').status, 'pending')

    @patch('lipila.momo_services.services.generate_transaction_id')
    @patch('lipila.momo_services.services.MtnMomo.request_to_pay')
    def test_create_payment_request_failed_400(self, mock_request_to_pay, mock_transaction_id):
        """Test failing request."""
        # Mocking MTN API responses
        mock_request_to_pay.return_value.status_code = 202
        mock_transaction_id.return_value = 'txn123'
       
        response = self.client.post(
            self.payment_url + '?transaction=payments', self.valid_payment_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
               

    @patch('lipila.momo_services.services.MtnMomo.get_payment_status')
    def test_retrieve_payment_status_success(self, mock_get_status):
        """Test retrieval of payment status."""
        # Mock MTN API response
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {
            'status': 'successful'}
        payment = Collection.objects.create(
            amount=100, transaction_id='txn123', payer='0966443322')

        response = self.client.get(
            self.payment_url + f'?transaction_id={payment.transaction_id}&transaction=payment')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'successful')

    @patch('lipila.momo_services.services.MtnMomo.get_payment_status')
    def test_retrieve_payment_status_failed(self, mock_get_status):
        """Test retrieval of payment status."""
        # Create a payment transaction for retrieval
        payment = Collection.objects.create(
            amount=100, transaction_id='txn123', payer='0966443322')

        # Mock MTN API response
        mock_get_status.return_value.status_code = 200
        mock_get_status.return_value.json.return_value = {'status': 'failed'}

        response = self.client.get(
            self.payment_url + f'?transaction_id={payment.transaction_id}&transaction=payment')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'failed')

    def test_retrieve_invalid_transaction(self):
        """Test retrieval with an invalid transaction ID."""
        response = self.client.get(
            self.payment_url + '?transaction_id=invalid_id&transaction=payment')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
