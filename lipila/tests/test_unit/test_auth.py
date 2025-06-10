from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.urls import reverse
from django.core import mail
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

# Import your views and models
from lipila.view.auth import (
    register_consumer,
    register_account_admin,
    register_business,
    activate_business,
    login_view,
)
from lipila.models import UserPayLaterAccount
from commanddesk.models import Businesse
from lipila.forms import UserRegistrationForm, BusinessSignupForm
from lipila.tokens import business_activation_token


class AuthManagementViewsTests(TestCase):
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass123"
        )
        self.client = Client()

    def test_register_consumer(self):
        """Test the consumer registration view."""
        # Simulate a POST request with valid data
        data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "testpass123",
            "confirm_password": "testpass123",
        }
        # Call the view
        response = self.client.post(reverse("accounts:register_consumer"), data)

        # Assert that the user was created and redirected
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("lbs:consumer_dashboard", args=["newuser"]))

        # Verify the user and associated account were created
        new_user = User.objects.get(username="newuser")
        self.assertTrue(UserPayLaterAccount.objects.filter(user=new_user).exists())

    def test_register_account_admin(self):
        """Test the account admin registration view."""
        # Simulate a POST request with valid data
        data = {
            "username": "adminuser",
            "email": "admin@example.com",
            "password": "testpass123",
            "confirm_password": "testpass123",
        }

        # Call the view
        response = self.client.post(reverse("accounts:register_account_admin"), data)

        # Assert that the user was created and redirected
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("accounts:register_business"))

        # Verify the user was created
        new_user = User.objects.get(username="adminuser")
        self.assertTrue(new_user is not None)

    def test_register_business(self):
        """Test the business registration view."""
        # Log in the user
        self.client.login(username="testuser", password="testpass123")

        # Simulate a POST request with valid data
        data = {
            "name": "Test Business",
            "address": "123 Test St",
            "phone": "1234567890",
            "province": "Copperbelt",
            "district": "Kitwe",
            "category": "retail",
        }
        
        # Call the view
        response = self.client.post(reverse("accounts:register_business"), data)

        # Assert that the business was created and redirected
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("lbs:dashboard"))

        # Verify the business was created
        business = Businesse.objects.get(name="Test Business")
        self.assertEqual(business.owner, self.user)

        # Verify the email was sent
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Activate Your Business Account", mail.outbox[0].subject)

    def test_activate_business(self):
        """Test the business activation view."""
        # Create a business
        business = Businesse.objects.create(
            name="Test Business",
            address="123 Test St",
            phone="1234567890",
            owner=self.user,
            is_active=False,
        )

        # Generate the activation token and UID
        uid = urlsafe_base64_encode(force_bytes(business.pk))
        token = business_activation_token.make_token(business)

        # Simulate a GET request to activate the business
        # Call the view
        response =  self.client.get(reverse("accounts:activate_business", args=[uid, token]))

        # Assert that the business was activated and redirected
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("lbs:dashboard"))

        # Verify the business is now active
        business.refresh_from_db()
        self.assertTrue(business.is_active)

    def test_invalid_business_activation(self):
        """Test an invalid token does not activate a business."""
        user = User.objects.create_user(username="bizowner", email="bizowner@example.com", password="password123")
        business = Businesse.objects.create(owner=user, name="Test Biz", is_active=False)

        uid = urlsafe_base64_encode(force_bytes(business.pk))
        invalid_token = "invalid-token"

        activation_url = reverse("accounts:activate_business", kwargs={"uidb64": uid, "token": invalid_token})
        response = self.client.get(activation_url, follow=True)

        business.refresh_from_db()
        self.assertFalse(business.is_active)

        self.assertContains(response, "Invalid activation link.")

    def test_login_view_success(self):
        """Test the login view with valid credentials."""
        # Simulate a POST request with valid credentials
        data = {
            "username_or_email": "testuser",
            "password": "testpass123",
        }
                
        # Call the view
        response = self.client.post(reverse("accounts:login"), data)

        # Assert that the response is a JSON success
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertIn(reverse("lbs:dashboard"), response.json()["success_url"])

    def test_login_view_failure(self):
        """Test the login view with invalid credentials."""
        # Simulate a POST request with invalid credentials
        data = {
            "username_or_email": "testuser",
            "password": "wrongpassword",
        }
        # Call the view
        response = self.client.post(reverse("accounts:login"), data)

        # Assert that the response is a JSON failure
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["success"])
        self.assertIn(reverse("accounts:login"), response.json()["fail_url"])