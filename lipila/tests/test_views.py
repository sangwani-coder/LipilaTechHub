from django.test import TestCase

# Create your tests here.
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from unittest.mock import patch
from django.conf import settings

class PaymentFormViewsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='test_user', password='password')
        self.mtn_api_url = settings.MTN_API_URL
        self.airtel_api_url = settings.AIRTEL_API_URL
        self.payment_url = reverse('lipila:submit_bill_collection_view')
        self.embedded_form_url = reverse('lipila:embedded_form')

    def test_bill_collection_view_view(self):
        # Ensure the bill_collection_view renders the correct template with correct context
        response = self.client.get(reverse('lipila:bill_collection_view'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'bill_collection.html')
        self.assertEqual(response.context['client'], self.user)

    def test_embedded_form_view_with_valid_client(self):
        # Test rendering with a valid client ID
        response = self.client.get(self.embedded_form_url, {
            "amount": "250",
            "description": "Test Payment",
            "provider": "mtn",
            "client_id": self.user.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'embedded_form.html')
        self.assertEqual(response.context['amount'], "250")
        self.assertEqual(response.context['description'], "Test Payment")
        self.assertEqual(response.context['provider'], "mtn")
        self.assertEqual(response.context['client'], self.user)

    def test_embedded_form_view_with_invalid_client(self):
        # Test rendering with an invalid client ID
        response = self.client.get(self.embedded_form_url, {
            "amount": "250",
            "description": "Test Payment",
            "provider": "mtn",
            "client_id": "invalid_id",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['client'], 'no client found')

    @patch('lipila.views.generate_reference', return_value="mock_ref_123")
    @patch('requests.post')
    def test_submit_bill_collection_view_success_mtn(self, mock_post, mock_generate_reference):
        # Simulate a successful API request
        mock_post.return_value.status_code = 201
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "client": "test_user",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'success.html')
        mock_post.assert_called_with(self.mtn_api_url + '?transaction=payment', json={
            "payer": "260971234567",
            "amount": "250",
            "reference": "Test Payment",
            "wallet_type": "MTN",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })

    @patch('lipila.views.generate_reference', return_value="mock_ref_123")
    @patch('requests.post')
    def test_submit_bill_collection_view_success_airtel(self, mock_post, mock_generate_reference):
        # Simulate a successful API request
        mock_post.return_value.status_code = 201
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "airtel",
            "amount": "250",
            "client": "test_user",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'success.html')
        mock_post.assert_called_with(self.airtel_api_url + '?transaction=payment', json={
            "payer": "260971234567",
            "amount": "250",
            "reference": "Test Payment",
            "wallet_type": "AIRTEL",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })       

    @patch('requests.post')
    def test_submit_bill_collection_view_failure(self, mock_post):
        # Simulate a failed API request
        mock_post.return_value.status_code = 400
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "client": "test_user",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'failed.html')

    def test_submit_bill_collection_view_invalid_client(self):
        # Test with an invalid client
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "client": "unknown_user",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 404)
        self.assertJSONEqual(response.content, {
            'status': 'error',
            'message': 'User not found',
        })
