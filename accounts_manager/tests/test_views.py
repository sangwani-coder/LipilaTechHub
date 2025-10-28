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
            "email": "john@example.com",
            "password": "Secret123!",
            "confirm_password": "Secret123!",
            "role": "patron",
        }
        response = self.client.post(reverse("accounts:register_patron"), data, follow=True)

        self.assertEqual(response.status_code, 200)
        user = User.objects.filter(email="john@example.com").first()
        self.assertIsNotNone(user)
        self.assertTrue(user.check_password("Secret123!"))

        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("patron:dashboard"), last_redirect)

    def test_post_invalid_data_shows_error(self):
        data = {"email": "bademail", "password": "x"}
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
            "email": "adminjoe@example.com",
            "password": "Admin123!",
            "confirm_password": "Admin123!",
            "role": "admin",
        }
        response = self.client.post(reverse("accounts:register_account_admin"), data, follow=True)
        self.assertEqual(response.status_code, 200)

        user = User.objects.filter(email="adminjoe@example.com").first()
        self.assertIsNotNone(user)
        self.assertEqual(user.role, "admin")
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("accounts:register_business"), last_redirect)

    def test_authenticated_user_redirects_to_register_business(self):
        user = User.objects.create_user(email="x@example.com", password="1234")
        self.client.login(email="x@example.com", password="1234")
        response = self.client.get(reverse("accounts:register_account_admin"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:register_business"), response.url)


class RegisterBusinessViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            password="pass123", email="biz@example.com"
        )

    def test_get_requires_login(self):
        url = reverse("accounts:register_business")
        response = self.client.get(url)
        # should redirect (custom_login_required)
        self.assertIn(response.status_code, (302, 403))

    @patch("accounts_manager.views.get_current_site", return_value=Mock(domain="testserver"))
    @patch("accounts_manager.views.send_mail", return_value=1)
    def test_post_valid_creates_business_and_sends_email(self, mock_send_mail, mock_site):
        self.client.login(username="biz@example.com", password="pass123")
        data = {"name": "Example Biz", "address": "Somewhere", "category": "other"}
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
        self.user = User.objects.create_user(email="owner@example.com", password="pass")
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
            password="mypassword", email="login@example.com", role="client"
        )

    def test_get_renders_login_form(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("next", response.context)

    def test_valid_client_login_redirects_to_lipila_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "login@example.com", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("lipila:dashboard"), last_redirect)

    def test_valid_admin_login_redirects_to_registration(self):
        User.objects.create_user(
            password="mypassword", email="admin@example.com", role="admin"
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "admin@example.com", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("accounts:register_business"), last_redirect)

    def test_valid_admin_login_redirects_to_console(self):
        admin = User.objects.create_user(
            password="mypassword", email="admin@example.com", role="admin"
        )
        Business.objects.create(name="MyBiz", admin=admin, is_active=False)
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "admin@example.com", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("console"), last_redirect)

    def test_valid_school_admin_login_redirects_to_skoolbit(self):
        admin = User.objects.create_user(
            password="mypassword", email="admin@example.com", role="admin"
        )
        Business.objects.create(name="MyBiz", admin=admin, is_active=False, category="education")
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "admin@example.com", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("skoolbit:dashboard"), last_redirect)

    def test_valid_teacher_login_redirects_to_skoolbit(self):
        User.objects.create_user(
            password="mypassword", email="teacher@example.com", role="teacher"
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "teacher@example.com", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("skoolbit:role_selection"), last_redirect)

    def test_valid_creator_login_redirects_to_patron_dashboard(self):
        User.objects.create_user(
            password="mypassword", email="creator@example.com", role="creator"
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "creator@example.com", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("patron:dashboard"), last_redirect)
        

    def test_valid_patron_login_redirects_to_patron_dashboard(self):
        User.objects.create_user(
            password="mypassword", email="patron@example.com", role="patron"
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "patron@example.com", "password": "mypassword"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        last_redirect = response.redirect_chain[-1][0]
        self.assertIn(reverse("patron:dashboard"), last_redirect)

    def test_invalid_login_shows_error(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username_or_email": "loginuser", "password": "wrongpass"},
            follow=True,
        )
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("Invalid credentials" in m.message for m in messages))

    def test_authenticated_user_redirects_to_console(self):
        self.client.login(email="login@example.com", password="mypassword")
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("console"), response.url)
