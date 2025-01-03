from django.test import TestCase
from unittest.mock import patch, MagicMock
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework import status
from api.views import AirtelTransactionRequestViewSet
from api.models import PaymentRequest, DisbursementRequest
from django.contrib.auth.models import User
from django.urls import reverse


class TestAirtelTransactionRequestViewSet(TestCase):
    def setUp(self):
        """Set up the test environment."""
        self.factory = APIRequestFactory()
        self.payment_url = reverse('api:airtel-transactions-list')
        self.user = User.objects.create_user(username="testuser", password="password")
        self.view = AirtelTransactionRequestViewSet.as_view({'post': 'create'})
        self.payment_data = {
            'api_user': self.user.pk,
            'wallet_type': 'AIRTEL',
            'amount': 100,
            'reference': 'random',
            'user_reference_id': 'txn123',
            "payer": "0970000000",
        }
        self.disbursement_data = {
            'api_user': self.user.pk,
            'wallet_type': 'AIRTEL',
            'reference': 'deposit',
            'user_reference_id': 'txn456',
            "amount": 150.0,
            "payee": "0970000001",
        }

    @patch("api.views.generate_transaction_id", return_value="TESTTXN12345")
    @patch("api.views.AirtelMomo")
    @patch("api.views.PaymentRequestSerializer")
    def test_create_payment_request_success(self, mock_serializer, mock_airtel_momo, mock_generate_transaction_id):
        """Test successful creation of a payment request."""
        mock_instance = MagicMock()
        mock_airtel_momo.return_value = mock_instance
        mock_instance.request_payment.return_value = MagicMock(
            status_code=200, json=lambda: {"status": "success"}
        )
        mock_serializer.return_value.is_valid.return_value = True
        mock_serializer.return_value.validated_data = self.payment_data
        mock_serializer.return_value.save.return_value = PaymentRequest(**self.payment_data)

        request = self.factory.post(
            self.payment_url,
            self.payment_data,
            format='json',
            QUERY_STRING='transaction=payment'
        )
        force_authenticate(request, user=self.user)
        response = self.view(request)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("message", response.data)
        self.assertEqual(response.data['message'], "Payment request initiated successfully")

    @patch("api.views.generate_transaction_id", return_value="TESTTXN12345")
    @patch("api.views.AirtelMomo")
    @patch("api.views.DisbursementRequestSerializer")
    def test_create_disbursement_request_success(self, mock_serializer, mock_airtel_momo, mock_generate_transaction_id):
        """Test successful creation of a disbursement request."""
        mock_instance = MagicMock()
        mock_airtel_momo.return_value = mock_instance
        mock_instance.disburse.return_value = MagicMock(status_code=202)
        mock_serializer.return_value.is_valid.return_value = True
        mock_serializer.return_value.validated_data = self.disbursement_data
        mock_serializer.return_value.save.return_value = DisbursementRequest(**self.disbursement_data)

        request = self.factory.post(
            self.payment_url,
            self.disbursement_data,
            format='json',
            QUERY_STRING='transaction=disbursement'
        )
        force_authenticate(request, user=self.user)
        response = self.view(request)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("status", response.data)
        self.assertEqual(response.data['status'], "processing")

    @patch("api.views.AirtelMomo")
    def test_create_payment_request_failure(self, mock_airtel_momo):
        """Test failure during payment request creation."""
        mock_instance = MagicMock()
        mock_airtel_momo.return_value = mock_instance
        mock_instance.request_payment.side_effect = Exception("API Error")

        request = self.factory.post(
            self.payment_url,
            self.payment_data,
            format='json',
            QUERY_STRING='transaction=payment'
        )
        force_authenticate(request, user=self.user)
        response = self.view(request)

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("error", response.data)

    @patch("api.views.AirtelMomo")
    def test_create_disbursement_request_failure(self, mock_airtel_momo):
        """Test failure during disbursement request creation."""
        mock_instance = MagicMock()
        mock_airtel_momo.return_value = mock_instance
        mock_instance.disburse.side_effect = Exception("API Error")

        request = self.factory.post(
            self.payment_url,
            self.disbursement_data,
            format='json',
            QUERY_STRING='transaction=disbursement'
        )
        force_authenticate(request, user=self.user)
        response = self.view(request)

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("error", response.data)
