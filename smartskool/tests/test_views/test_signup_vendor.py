from django.contrib.auth.models import User
from unittest.mock import patch
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from ..base_test_case import MyBaseTestCase
from smartskool.models import LoanVendor


class SignupVendorUserTest(APITestCase):
    """
    Test the Creation of users(Vendors).
    """
    def setUp(self):
        self.signup_vendor = reverse('smartskool:signup_vendor')
        self.user1 = User.objects.create_user(
            username="testuser", password="password123", email="lender@example.com")
        self.user1 = User.objects.create_user(
            username="testvendor", password="password123", email="seller@example.com")
        self.f_lender = LoanVendor.objects.create(vendor_name="Test Finance", school_address="123 Street", vendor_id=123400, role="lender",
                                            vendor_phone="1234567890", vendor_email="vendor@example.com", owner=self.user1)
        self.f_seller = LoanVendor.objects.create(vendor_name="Test Seller", school_address="123 Street", vendor_id=123401, role="seller",
                                            vendor_phone="1234567890", vendor_email="seller@example.com", owner=self.user2)
        

    @patch("smartskool.models.LoanVendor.generate_unique_vendor_id", return_value='123456')
    def test_signup_a_finance_vendor_valid(self, mock_generate_sch_id):
        response = self.client.post(
            self.signup_vendor, self.valid_school_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("message", response.data)
        self.assertIn("user", response.data)
        self.assertIn("vendor", response.data)
        self.assertEqual(response.data['user']['email'], 'lender@email.com')
        self.assertEqual(response.data['vendor']['vendor_id'], '123456')
        self.assertEqual(response.data['vendor']['role'], 'lender')
        self.assertTrue(LoanVendor.objects.count(), 2)
        self.assertTrue(LoanVendor.objects.get(pk=1).vendor_id, 123400)

    @patch("smartskool.models.LoanVendor.generate_unique_vendor_id", return_value='123456')
    def test_signup_a_supply_vendor_valid(self, mock_generate_sch_id):
        response = self.client.post(
            self.signup_vendor, self.valid_school_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("message", response.data)
        self.assertIn("user", response.data)
        self.assertIn("vendor", response.data)
        self.assertEqual(response.data['user']['email'], 'seller@email.com')
        self.assertEqual(response.data['vendor']['vendor_id'], '123456')
        self.assertEqual(response.data['vendor']['role'], 'seller')
        self.assertTrue(LoanVendor.objects.get(pk=2).vendor_id, 123401)

    @patch("smartskool.models.LoanVendor.generate_unique_vendor_id", return_value='123456')
    def test_signup_a_vendor_fail_vendorname_exists(self, mock_generate_sch_id):
        response = self.client.post(
            self.signup_vendor, self.duplicate_school_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("vendor", response.data)