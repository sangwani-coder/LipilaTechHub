from django.test import TestCase

# Create your tests here.
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from unittest.mock import patch
from django.conf import settings
from lipila.models import Businesse


class BillCollectionViewGetTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=self.user,
            business_category='retail'
        )
        
    def test_bill_collection_view(self):
        self.client.login(username='testuser', password='testpassword')
        response = self.client.get(reverse('lipila:bill_collection'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'lipila/bill_collection.html')
        self.assertContains(response, 'Test Business')
        self.assertContains(response, '123456')

    def test_qr_bill_payment_view(self):
        response = self.client.get(reverse('lipila:bill_payment', args=['123456']))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'lipila/qr_bill_payment.html')
        self.assertContains(response, 'Test Business')
        self.assertContains(response, '123456')


class BillCollectionViewPostTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='test_user', password='password')
        self.business = Businesse.objects.create(
            name="Test Business",
            address="Test Address",
            phone="260971234567",
            owner=self.user
        )
        self.mtn_api_url = settings.MTN_API_URL
        self.airtel_api_url = settings.AIRTEL_API_URL
        self.payment_url = reverse('lipila:submit_bill_collection')
        self.client.force_login(self.user)

    def test_bill_collection_view_view(self):
        # Ensure the bill_collection_view renders the correct template with correct context
        response = self.client.get(reverse('lipila:bill_collection'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'lipila/bill_collection.html')
        

    @patch('lipila.views.generate_reference', return_value="mock_ref_123")
    @patch('requests.post')
    def test_submit_bill_collection_view_success_mtn(self, mock_post, mock_generate_reference):
        # Simulate a successful API request
        mock_post.return_value.status_code = 201
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "store_code": self.business.unique_id,
            "amount": "250",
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
            "store_code": self.business.unique_id,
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
            "store_code": self.business.unique_id,
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'failed.html')

    def test_submit_bill_collection_view_invalid_client(self):
        self.client.logout()
        # Test with an invalid client
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "store_code": "unknownstore",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 404)
        self.assertJSONEqual(response.content, {
            'status': 'error',
            'message': 'User not found',
        })
    