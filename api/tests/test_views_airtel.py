from django.contrib.auth.models import User
from django.urls import reverse
from django.test import TestCase
from unittest.mock import patch, MagicMock
from rest_framework.test import force_authenticate, APITestCase
from rest_framework import status
from api.views import AirtelTransactionViewSet
from api.models import PaymentRequest, DisbursementRequest


class TestAirtelCollectionRequestViewSet(APITestCase):
    def setUp(self):
        """Set up the test environment."""
        self.payment_url = reverse('api:airtel-transactions-list')
        self.user = User.objects.create_user(username="testuser", password="password")
        self.view = AirtelTransactionViewSet.as_view({'post': 'create'})
        self.payment_data = {
            'api_user': self.user.pk,
            'wallet_type': 'airtel',
            'amount': 100,
            'reference': 'random',
            'user_reference_id': 'txn123',
            "payer": "0970000000",
        }
        self.disbursement_data = {
            'api_user': self.user.pk,
            'wallet_type': 'airtel',
            'reference': 'deposit',
            'user_reference_id': 'txn456',
            "amount": 150.0,
            "payee": "0970000001",
        }

    @patch("api.views.generate_transaction_id", return_value="TESTTXN12345")
    @patch("api.views.AirtelMomo.request_payment")
    @patch("api.views.AirtelMomo.authorization")
    def test_create_payment_request_success(self, mock_auth, mock_payment, mock_generate_transaction_id):
        """Test successful creation of a payment request."""
        mock_auth.authorization.return_value = 'access_token'
        mock_payment.return_value.status_code = 200
        mock_payment.return_value.json.return_value = {
            'status_code':200, 'status':'success'
        }
                       
        response = self.client.post(self.payment_url + '?transaction=payment',self.payment_data,format='json',
        )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("message", response.data)
        self.assertEqual(response.data['message'], "Payment request initiated successfully")

    @patch("api.views.generate_transaction_id", return_value="TESTTXN12345")
    @patch("api.views.AirtelMomo.disburse")
    @patch("api.views.AirtelMomo.authorization")
    def test_create_disbursement_request_success(self, mock_auth, mock_disburse, mock_generate_transaction_id):
        """Test successful creation of a disbursement request."""
        mock_auth.authorization.return_value = 'access_token'
        mock_disburse.return_value.status_code = 202

        response = self.client.post(
            self.payment_url + '?transaction=disbursement',self.disbursement_data,
            format='json',
        )
       
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], "pending")

    @patch("api.views.generate_transaction_id", return_value="TESTTXN12345")
    @patch("api.views.AirtelMomo.get_transaction_status")
    @patch("api.views.AirtelMomo.authorization")
    def test_get_transaction_status(self, mock_auth, mock_retrieve, mock_generate_transaction_id):
        """Test retrieving the status transaction."""
        mock_auth.authorization.return_value = 'access_token'
        mock_retrieve.return_value.status_code = 200
        mock_retrieve.return_value.json.return_value = {
            'status_code':200, 'status':'successful'
        }
        payment = PaymentRequest.objects.create(
            amount=100, transaction_id='txn123', payer='0966443322')

        response = self.client.get(
            self.payment_url + f'?transaction_id={payment.transaction_id}&transaction=payment')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'successful')

   