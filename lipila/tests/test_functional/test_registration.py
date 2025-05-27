from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse
import time

from .base import FunctionalTest


class UserRegistrationTests(FunctionalTest):
    """Selenium functional tests for user registration."""

    def test_consumer_registration(self):
        """Test that a user can register as a consumer successfully."""
        self.BROWSER.get(f"{self.live_server_url}{reverse('accounts:register_consumer')}")

        # Fill out the form
        self.BROWSER.find_element(By.NAME, "username").send_keys("testuser")
        self.BROWSER.find_element(By.NAME, "email").send_keys("testuser@example.com")
        self.BROWSER.find_element(By.NAME, "password").send_keys("password123")
        self.BROWSER.find_element(By.NAME, "confirm_password").send_keys("password123")

        # Submit form
        self.BROWSER.find_element(By.ID, "register-btn").click()

        # Wait for redirection
        time.sleep(2)

        # Check if redirected to consumer dashboard
        expected_url = f"{self.live_server_url}{reverse('lbs:consumer_dashboard', kwargs={'user': 'testuser'})}"
        self.assertEqual(self.BROWSER.current_url, expected_url)

        # Check success message
        success_message = self.BROWSER.find_element(By.CLASS_NAME, "messages").text
        self.assertIn("Account created successfully.", success_message)

    def test_admin_registration(self):
        """Test that an admin can register successfully."""
        self.BROWSER.get(f"{self.live_server_url}{reverse('accounts:register_account_admin')}")

        # Fill out the form
        self.BROWSER.find_element(By.NAME, "username").send_keys("adminuser")
        self.BROWSER.find_element(By.NAME, "email").send_keys("admin@example.com")
        self.BROWSER.find_element(By.NAME, "password").send_keys("password123")
        self.BROWSER.find_element(By.NAME, "confirm_password").send_keys("password123")

        # Submit form
        self.BROWSER.find_element(By.ID, "register-btn").click()

        # Wait for redirection
        time.sleep(2)

        # Check if redirected to business registration
        expected_url = f"{self.live_server_url}{reverse('accounts:register_business')}"
        self.assertEqual(self.BROWSER.current_url, expected_url)

    def test_business_registration(self):
        """Test that an admin can register a business successfully."""
        # First, log in a user
        self.BROWSER.get(f"{self.live_server_url}{reverse('accounts:register_account_admin')}")

        self.BROWSER.find_element(By.NAME, "username").send_keys("bizuser")
        self.BROWSER.find_element(By.NAME, "email").send_keys("biz@example.com")
        self.BROWSER.find_element(By.NAME, "password").send_keys("password123")
        self.BROWSER.find_element(By.NAME, "confirm_password").send_keys("password123")
        self.BROWSER.find_element(By.ID, "register-btn").click()

        # Wait for redirection
        time.sleep(2)

        # Now register a business
        self.BROWSER.find_element(By.NAME, "name").send_keys("Test Business")
        self.BROWSER.find_element(By.NAME, "category").send_keys("Retail")
        self.BROWSER.find_element(By.NAME, "address").send_keys("123 Test Street")

        # Submit form
        self.BROWSER.find_element(By.ID, "register-btn").click()

        # Wait for redirection
        time.sleep(2)

        # Check if redirected to dashboard
        expected_url = f"{self.live_server_url}{reverse('lbs:dashboard')}"
        self.assertEqual(self.BROWSER.current_url, expected_url)

    def test_invalid_business_activation(self):
        """Test an invalid activation link does not activate a business."""
        self.BROWSER.get(f"{self.live_server_url}{reverse('accounts:activate_business', kwargs={'uidb64': 'invalid', 'token': 'invalid'})}")

        # Wait for error message to appear
        time.sleep(2)

        error_message = self.BROWSER.find_element(By.CLASS_NAME, "messages").text
        self.assertIn("Invalid activation link.", error_message)
