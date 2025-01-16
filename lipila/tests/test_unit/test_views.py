from django.test import TestCase

# Create your tests here.
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from unittest.mock import patch
from django.conf import settings
from lipila.models import Businesse, LipilaPromotionDiscount as Discount
from CommandDesk.models import Collection
from datetime import timedelta
from django.utils.timezone import now

class BillCollectionViewGetTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=self.user,
            category='retail'
        )
        

    def test_mobile_money_payment_view(self):
        response = self.client.get(reverse('lipila:mobile_money_payment', args=['123456']))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'lipila/payment_complete.html')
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
        
    @patch('lipila.views.generate_reference', return_value="mock_ref_123")
    @patch('requests.get')
    @patch('requests.post')
    def test_submit_payment_view_success_mtn(self, mock_post, mock_get, mock_ref):
        # Simulate a successful API request
        mock_post.return_value.status_code = 201
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "message": "SUCCESSFUL"
        }
        response = self.client.post(self.payment_url, {
            "mobile_number": "0961234567",
            "provider": "mtn",
            "store": self.business.unique_id,
            "amount": "250",
            "description": "Test Payment",
        })
        transaction = Collection.objects.all()
        self.assertEqual(len(transaction), 1)
        self.assertEqual(transaction[0].status, 'successful')
        self.assertEqual(response.status_code, 200)
        mock_post.assert_called_with(self.mtn_api_url + '?transaction=payment', json={
            "payer": "0961234567",
            "amount": "250",
            "reference": "Test Payment",
            "wallet_type": "mtn",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })
        self.assertTemplateUsed(response, 'success.html')

    @patch('lipila.views.generate_reference', return_value="mock_ref_123")
    @patch('requests.get')
    @patch('requests.post')
    def test_submit_payment_view_success_airtel(self, mock_post, mock_get, mock_ref):
        # Simulate a successful API request
        mock_post.return_value.status_code = 201
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "message": "SUCCESSFUL"
        }
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "airtel",
            "amount": "250",
            "store": self.business.unique_id,
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'success.html')
        mock_post.assert_called_with(self.airtel_api_url + '?transaction=payment', json={
            "payer": "260971234567",
            "amount": "250",
            "reference": "Test Payment",
            "wallet_type": "airtel",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })       

    @patch('requests.post')
    def test_submit_payment_view_failure(self, mock_post):
        # Simulate a failed API request
        mock_post.return_value.status_code = 400
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "store": self.business.unique_id,
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'failed.html')

    def test_submit_payment_view_invalid_client(self):
        self.client.logout()
        # Test with an invalid client
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "store": "unknownstore",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, 'failed.html')
    

class DiscountPaymentTest(TestCase):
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

    @patch('lipila.views.generate_reference', return_value="mock_ref_123")
    @patch('requests.get')
    @patch('requests.post')
    def test_discounted_payment_view_success(self, mock_post, mock_get, mock_ref):
        discount = Discount.objects.create(
            customer=self.business,
            discount_type="PERCENTAGE",
            value=10,
            start_time=now() - timedelta(hours=1),
            end_time=now() + timedelta(hours=1),
            max_purchases=10,
        )
        # Simulate a successful API request
        mock_post.return_value.status_code = 201
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "message": "SUCCESSFUL"
        }
        response = self.client.post(self.payment_url, {
            "mobile_number": "0961234567",
            "provider": "mtn",
            "store": self.business.unique_id,
            "amount": "100",
            "description": "Test Payment",
        })
        transaction = Collection.objects.get(reference="mock_ref_123")
        self.assertEqual(transaction.amount, 100)
        self.assertEqual(transaction.status, 'successful')
        self.assertEqual(response.status_code, 200)
        mock_post.assert_called_with(self.mtn_api_url + '?transaction=payment', json={
            "payer": "0961234567",
            "amount": "90",
            "reference": "Test Payment",
            "wallet_type": "mtn",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })
        self.assertTemplateUsed(response, 'success.html')