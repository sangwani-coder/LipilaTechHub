from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.messages import get_messages
from unittest.mock import patch, Mock

from commanddesk.models import Business
from accounts_manager.tokens import business_activation_token

User = get_user_model()


class RegisterPatronViewTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_get_renders_form(self):
        response = self.client.get(reverse("accounts:register_patron"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)

    def test_post_valid_registration_creates_user_and_redirects(self):
        data = {
            "username": "johnpatron",
            "email": "john@example.com",
            "password": "Secret123!",
            "confirm_password": "Secret123!",
            "user_type": "patron",
        }
        response = self.client.post(reverse("accounts:register_patron"), data, follow=True)

        self.assertEqual(response.status_code, 200)
        user = User.objects.filter(username="johnpatron").first()
        self.assertIsNotNone(user)
        self.assertTrue(user.check_password("Secret123!"))

        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("patron:dashboard"), last_redirect)

    def test_post_invalid_data_shows_error(self):
        data = {"username": "", "email": "bademail", "password": "x"}
        response = self.client.post(reverse("accounts:register_patron"), data)
        self.assertEqual(response.status_code, 200)
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("error" in m.tags for m in messages))


class RegisterAccountAdminViewTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_get_renders_form(self):
        response = self.client.get(reverse("accounts:register_account_admin"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)

    def test_post_valid_creates_admin_and_redirects(self):
        data = {
            "username": "adminjoe",
            "email": "adminjoe@example.com",
            "password": "Admin123!",
            "confirm_password": "Admin123!",
            "user_type": "admin",
        }
        response = self.client.post(reverse("accounts:register_account_admin"), data, follow=True)
        self.assertEqual(response.status_code, 200)

        user = User.objects.filter(username="adminjoe").first()
        self.assertIsNotNone(user)
        self.assertEqual(user.user_type, "admin")
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("accounts:register_business"), last_redirect)

    def test_authenticated_user_redirects_to_register_business(self):
        user = User.objects.create_user(username="x", password="1234")
        self.client.login(username="x", password="1234")
        response = self.client.get(reverse("accounts:register_account_admin"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:register_business"), response.url)


class RegisterBusinessViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="bizuser", password="pass123", email="biz@example.com"
        )

    def test_get_requires_login(self):
        url = reverse("accounts:register_business")
        response = self.client.get(url)
        # should redirect (custom_login_required)
        self.assertIn(response.status_code, (302, 403))

    @patch("accounts_manager.views.get_current_site", return_value=Mock(domain="testserver"))
    @patch("accounts_manager.views.send_mail", return_value=1)
    def test_post_valid_creates_business_and_sends_email(self, mock_send_mail, mock_site):
        self.client.login(username="bizuser", password="pass123")
        data = {"name": "BizName", "address": "Somewhere", "category": "other"}
        response = self.client.post(reverse("accounts:register_business"), data, follow=True)

        self.assertEqual(response.status_code, 200)
        business = Business.objects.filter(admin=self.user).first()
        self.assertIsNotNone(business)
        mock_send_mail.assert_called_once()
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("Business account created" in m.message for m in messages))


class ActivateBusinessViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="owner", password="pass")
        self.business = Business.objects.create(name="MyBiz", admin=self.user, is_active=False)

    def test_valid_token_activates_business(self):
        uidb64 = urlsafe_base64_encode(force_bytes(self.business.pk))
        token = business_activation_token.make_token(self.business)
        url = reverse("accounts:activate_business", args=[uidb64, token])
        from urllib.parse import unquote
        response = self.client.get(url, follow=True)
        self.business.refresh_from_db()
        self.assertTrue(self.business.is_active)
        last_redirect = response.redirect_chain[-1][0]
        last_redirect = unquote(last_redirect)
        self.assertIn(reverse("console"), last_redirect)

    
    def test_invalid_token_shows_error(self):
        uidb64 = urlsafe_base64_encode(force_bytes(self.business.pk))
        url = reverse("accounts:activate_business", args=[uidb64, "badtoken"])
        response = self.client.get(url, follow=True)

        self.business.refresh_from_db()
        self.assertFalse(self.business.is_active)
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("Invalid activation link" in m.message for m in messages))


class LoginViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="loginuser", password="mypassword", email="login@example.com"
        )

    def test_get_renders_login_form(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("next", response.context)

    def test_valid_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "loginuser", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("patron:dashboard"), last_redirect)

    def test_invalid_login_shows_error(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "nope", "password": "wrongpass"},
            follow=True,
        )
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("Invalid credentials" in m.message for m in messages))

    def test_authenticated_user_redirects_to_console(self):
        self.client.login(username="loginuser", password="mypassword")
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("console"), response.url)
