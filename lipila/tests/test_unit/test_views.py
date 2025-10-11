from datetime import timedelta
from django.utils.timezone import now
from django.test import TestCase, Client
from django.urls import reverse
from django.conf import settings
from unittest.mock import patch
from lipila.models import LipilaPromotionDiscount as Discount
from lipila.models import Collection
from commanddesk.models import Business
from django.contrib.auth import get_user_model
User = get_user_model()

class BillCollectionViewGetTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.business = Business.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=self.user,
            category='retail'
        )        

    def test_process_payment_view(self):
        response = self.client.get(reverse('lipila:process_payment', args=['123456']))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'lipila/regular/payment_complete.html')
        self.assertContains(response, 'Test Business')
        self.assertContains(response, '123456')


class BillCollectionViewPostTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='test_user', password='password')
        self.business = Business.objects.create(
            name="Test Business",
            address="Test Address",
            phone="260971234567",
            owner=self.user
        )
        self.mtn_api_url = settings.LIPILA_MTN_ENDPOINT
        self.airtel_api_url = settings.LIPILA_AIRTEL_ENDPOINT
        self.payment_url = reverse('quickquote:complete_payment')
        self.client.force_login(self.user)
        
    @patch('lipila.views.payment.generate_reference', return_value="mock_ref_123")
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
            "unique_id": self.business.unique_id,
            "amount": "250",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        parsed_response = response.json()
        self.assertTrue(parsed_response['success'])
        self.assertIn('success_url', parsed_response)
        mock_post.assert_called_with(self.mtn_api_url + '?transaction=payment', json={
            "payer": "0961234567",
            "amount": "250",
            "reference": "Test Payment",
            "wallet_type": "mtn",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })
        
        collection = Collection.objects.all()
        self.assertEqual(len(collection), 1)
        self.assertEqual(collection[0].status, 'successful')

    @patch('lipila.views.payment.generate_reference', return_value="mock_ref_123")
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
            "unique_id": self.business.unique_id,
            "description": "Test Payment",
        })
        parsed_response = response.json()
        self.assertTrue(parsed_response['success'])
        self.assertIn('success_url', parsed_response)
        self.assertEqual(response.status_code, 200)
        mock_post.assert_called_with(self.airtel_api_url + '?transaction=payment', json={
            "payer": "260971234567",
            "amount": "250",
            "reference": "Test Payment",
            "wallet_type": "airtel",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })       

    @patch('requests.post')
    def test_submit_payment_view_failure_mtn(self, mock_post):
        # Simulate a failed API request
        mock_post.return_value.status_code = 400
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "unique_id": self.business.unique_id,
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        parsed_response = response.json()
        self.assertIn('fail_url', parsed_response)
        self.assertFalse(parsed_response['success'])
        

    def test_submit_payment_view_invalid_client(self):
        self.client.logout()
        # Test with an invalid client
        response = self.client.post(self.payment_url, {
            "mobile_number": "260971234567",
            "provider": "mtn",
            "amount": "250",
            "unique_id": "unknownunique_id",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 404)
        parsed_response = response.json()
        self.assertIn('fail_url', parsed_response)
        self.assertFalse(parsed_response['success'])
    

class DiscountPaymentTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='test_user', password='password')
        self.business = Business.objects.create(
            name="Test Business",
            address="Test Address",
            phone="260971234567",
            owner=self.user
        )
        self.mtn_api_url = settings.LIPILA_MTN_ENDPOINT
        self.airtel_api_url = settings.LIPILA_AIRTEL_ENDPOINT
        self.payment_url = reverse('quickquote:complete_payment')

    @patch('lipila.views.payment.generate_reference', return_value="mock_ref_123")
    @patch('requests.get')
    @patch('requests.post')
    def test_discount_payment_zero_success(self, mock_post, mock_get, mock_ref):

        mock_post.return_value.status_code = 201
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "message": "SUCCESSFUL"
        }
        response = self.client.post(self.payment_url, {
            "mobile_number": "0961234567",
            "provider": "mtn",
            "unique_id": self.business.unique_id,
            "amount": "100",
            "description": "Test Payment",
        })
        parsed_response = response.json()
        self.assertTrue(parsed_response['success'])
        self.assertIn('success_url', parsed_response)
        self.assertEqual(response.status_code, 200)
        collection = Collection.objects.get(reference="mock_ref_123")
        self.assertEqual(collection.amount, 100)
        self.assertEqual(collection.status, 'successful')
        parsed_response = response.json()
        
        mock_post.assert_called_with(self.mtn_api_url + '?transaction=payment', json={
            "payer": "0961234567",
            "amount": "100",
            "reference": "Test Payment",
            "wallet_type": "mtn",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })
        


    @patch('lipila.views.payment.generate_reference', return_value="mock_ref_123")
    @patch('requests.get')
    @patch('requests.post')
    def test_discount_payment_percentage_success(self, mock_post, mock_get, mock_ref):
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="percentage"
        discount.value=10
        discount.start_time=now() - timedelta(hours=1)
        discount.end_time=now() + timedelta(hours=1)
        discount.max_purchases=10
        discount.save()
        mock_post.return_value.status_code = 201
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "message": "SUCCESSFUL"
        }
        response = self.client.post(self.payment_url, {
            "mobile_number": "0961234567",
            "provider": "mtn",
            "unique_id": self.business.unique_id,
            "amount": "100",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        parsed_response = response.json()
        self.assertTrue(parsed_response['success'])
        self.assertIn('success_url', parsed_response)
        self.assertEqual(response.status_code, 200)
        collection = Collection.objects.get(reference="mock_ref_123")
        self.assertEqual(collection.amount, 100)
        self.assertEqual(collection.status, 'successful')
        mock_post.assert_called_with(self.mtn_api_url + '?transaction=payment', json={
            "payer": "0961234567",
            "amount": "90",
            "reference": "Test Payment",
            "wallet_type": "mtn",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })


    @patch('lipila.views.payment.generate_reference', return_value="mock_ref_123")
    @patch('requests.get')
    @patch('requests.post')
    def test_discount_payment_fixed_success(self, mock_post, mock_get, mock_ref):
        discount = Discount.objects.get(business=self.business)
        discount.value=20
        discount.start_time=now() - timedelta(hours=1)
        discount.end_time=now() + timedelta(hours=1)
        discount.max_purchases=10
        discount.save()
        mock_post.return_value.status_code = 201
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "message": "SUCCESSFUL"
        }
        response = self.client.post(self.payment_url, {
            "mobile_number": "0961234567",
            "provider": "mtn",
            "unique_id": self.business.unique_id,
            "amount": "100",
            "description": "Test Payment",
        })
        self.assertEqual(response.status_code, 200)
        parsed_response = response.json()
        self.assertTrue(parsed_response['success'])
        self.assertIn('success_url', parsed_response)
        self.assertEqual(response.status_code, 200)
        collection = Collection.objects.get(reference="mock_ref_123")
        self.assertEqual(collection.amount, 100)
        self.assertEqual(collection.status, 'successful')
        mock_post.assert_called_with(self.mtn_api_url + '?transaction=payment', json={
            "payer": "0961234567",
            "amount": "80",
            "reference": "Test Payment",
            "wallet_type": "mtn",
            "user_reference_id": "mock_ref_123",
            "api_user": self.user.pk,
        })