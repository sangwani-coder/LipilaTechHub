from django.test import TestCase, Client
from django.urls import reverse
from unittest.mock import patch, MagicMock
from lipila_sdk.models import AppRegistration
from django.contrib.auth import get_user_model as User
from CommandDesk.models import Collection
from api.utils import generate_transaction_id, generate_reference


class SubmitBillCollectionTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.api_key = generate_transaction_id()
        self.user = User().objects.create_user(username="testuser", password="testpassword")
        self.app_registration = AppRegistration.objects.create(
            unique_id="test_app_id", api_key=self.api_key, owner=self.user
        )
        self.valid_data = {
            "mobile_number": "123456789",
            "provider": "mtn",
            "amount": "100",
            "appId": "test_app_id",
            "apiKey": self.api_key,
            "description": "Test payment",
        }
        self.invalid_data = self.valid_data.copy()
        self.invalid_data["appId"] = "invalid_app_id"

    @patch("requests.post")
    @patch("requests.get")
    def test_submit_bill_collection_authenticated_user(self, mock_get, mock_post):
        self.client.login(username="testuser", password="testpassword")
        mock_post.return_value = MagicMock(status_code=201)
        mock_get.return_value = MagicMock(
            status_code=200, json=lambda: {"success": True}
        )

        response = self.client.post(reverse("submit_bill_collection"), data=self.valid_data)
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"success": True})
        self.assertTrue(Collection.objects.filter(owner=self.user).exists())

    @patch("requests.post")
    @patch("requests.get")
    def test_submit_bill_collection_unauthenticated_user_valid_app(self, mock_get, mock_post):
        mock_post.return_value = MagicMock(status_code=201)
        mock_get.return_value = MagicMock(
            status_code=200, json=lambda: {"success": "successful"}
        )

        response = self.client.post(reverse("submit_bill_collection"), data=self.valid_data)
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"success": True})
        transaction = Collection.objects.get()
        self.assertEqual(transaction.owner, self.user)

    def test_submit_bill_collection_invalid_app(self):
        response = self.client.post(reverse("submit_bill_collection"), data=self.invalid_data)
        self.assertEqual(response.status_code, 404)
        self.assertJSONEqual(response.content, {"status": "error", "message": "App not found"})

    def test_submit_bill_collection_invalid_method(self):
        response = self.client.get(reverse("submit_bill_collection"))
        self.assertEqual(response.status_code, 400)
        self.assertJSONEqual(response.content, {"status": "error", "message": "Invalid request method"})

    @patch("requests.post")
    def test_submit_bill_collection_payment_failed(self, mock_post):
        mock_post.return_value = MagicMock(status_code=400, json=lambda: {"error": "failed"})
        response = self.client.post(reverse("submit_bill_collection"), data=self.valid_data)
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"success": False, "message": "Payment failed."})
        transactions = Collection.objects.get()
        self.assertEqual(transactions.status, "failed")
