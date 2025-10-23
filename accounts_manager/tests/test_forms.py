from django.test import TestCase
from django import forms
from unittest.mock import patch

from django.contrib.auth import get_user_model

from commanddesk.models import Business
from accounts_manager.forms import (
    UserEditForm,
    UserRegistrationForm,
    BusinessSignupForm,
    BusinessEditForm,
)

User = get_user_model()


class UserFormsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="jane@example.com",
            password="safe-pass-123",
            first_name="Jane",
            last_name="Doe",
        )

    def test_user_edit_form_email_readonly(self):
        form = UserEditForm(instance=self.user)
        widget = form.fields["email"].widget
        # readonly attribute should be present
        self.assertIn("readonly", widget.attrs)

    def test_user_registration_password_mismatch(self):
        form = UserRegistrationForm(
            data={
                "email": "new@example.com",
                "role": "patron",
                "password1": "password1",
                "password2": "different",
            },
            role="patron",
        )
        self.assertFalse(form.is_valid())
        # clean() adds a non-field error when passwords don't match
        self.assertTrue(form.errors)
        self.assertIn("__all__", form.errors)

    def test_user_registration_role_choices_limited_for_patron(self):
        form = UserRegistrationForm(data={"email": "a@b.com", "password1": "x", "password2": "x"}, role="patron")
        choices = form.fields["role"].choices
        # Expect only 'creator' and 'patron' choices when role='patron'
        self.assertIn(("creator", "Creator"), choices)
        self.assertIn(("patron", "Patron"), choices)
        self.assertEqual(len(choices), 2)


class BusinessFormsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="jane@example.com",
            password="safe-pass-123",
            first_name="Jane",
            last_name="Doe",
            role="admin"
        )

    def test_business_signup_invalid_district_choice(self):
        # patch get_city_choices to return a limited set
        with patch("accounts_manager.forms.get_city_choices", return_value=[("Lusaka", "Lusaka")]):
            form = BusinessSignupForm(
                data={
                    "category": "retail",
                    "name": "Test Biz",
                    "address": "123 Road",
                    "province": "SomeProvince",
                    "district": "InvalidCity",
                }
            )
            self.assertFalse(form.is_valid())
            self.assertIn("district", form.errors)

    def test_business_signup_save_raises_if_name_exists(self):
        Business.objects.create(name="Existing Business", category="retail", admin=self.admin)
        with patch("accounts_manager.forms.get_city_choices", return_value=[]):
            form = BusinessSignupForm(
                data={
                    "category": "retail",
                    "name": "Existing Business",
                    "address": "Addr",
                    "province": "",
                    "district": "",
                }
            )
            # form may be valid w.r.t fields, but save() should raise ValidationError
            self.assertTrue(form.is_valid())
            with self.assertRaises(forms.ValidationError):
                form.save()

    def test_business_signup_form_address_widget_is_textarea(self):
        form = BusinessSignupForm()
        widget = form.fields["address"].widget
        # widget should be a Textarea
        from django.forms import widgets as form_widgets

        self.assertIsInstance(widget, form_widgets.Textarea)


    def test_business_edit_form_address_widget_is_textarea(self):
        form = BusinessEditForm()
        widget = form.fields["address"].widget
        # widget should be a Textarea
        from django.forms import widgets as form_widgets

        self.assertIsInstance(widget, form_widgets.Textarea)