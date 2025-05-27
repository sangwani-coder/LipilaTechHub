from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from django.contrib.auth import get_user_model
from django.urls import reverse
import time

from .base import FunctionalTest
from commanddesk.models import Businesse
User = get_user_model()

class LoginTest(FunctionalTest):
    def setUp(self):
        """Set up a test user"""
        super().setUp()
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="testpassword")

    def test_username_login_with_valid_credentials(self):
        """Test Username login using valid credentials"""
        self.BROWSER.get(self.live_server_url + reverse("accounts:login"))

        # Find input fields and submit button
        username_field = self.BROWSER.find_element(By.NAME, "username_or_email")
        password_field = self.BROWSER.find_element(By.NAME, "password")
        login_button = self.wait_for(element_id="login-btn")

        # Enter login details
        username_field.send_keys("testuser")
        password_field.send_keys("testpassword")
        login_button.click()


        # Wait for JavaScript-based redirection by checking URL change
        WebDriverWait(self.BROWSER, 10).until(
            lambda driver: driver.current_url != self.live_server_url + reverse("accounts:login")
        )

        # Check if redirected URL is the expected dashboard
        self.assertIn(reverse("lbs:dashboard"), self.BROWSER.current_url)

    def test_email_login_with_valid_credentials(self):
        """Test Email login using valid credentials"""
        user = User.objects.create_user(username="emailuser", email="email@example.com", password="testpassword")

        self.BROWSER.get(self.live_server_url + reverse("accounts:login"))

        # Find input fields and submit button
        username_field = self.BROWSER.find_element(By.NAME, "username_or_email")
        password_field = self.BROWSER.find_element(By.NAME, "password")
        login_button = self.wait_for(element_id="login-btn")

        # Enter login details
        username_field.send_keys("email@example.com")
        password_field.send_keys("testpassword")
        login_button.click()

        time.sleep(2)
        # Wait for JavaScript-based redirection by checking URL change
        WebDriverWait(self.BROWSER, 10).until(
            lambda driver: driver.current_url != self.live_server_url + reverse("accounts:login")
        )

        # Check if redirected URL is the expected dashboard
        self.assertIn(reverse("lbs:dashboard"), self.BROWSER.current_url)

    def test_login_with_invalid_credentials(self):
        """Test login with invalid credentials"""
        self.BROWSER.get(self.live_server_url + reverse("accounts:login"))

        # Find input fields and login button
        username_field = self.BROWSER.find_element(By.NAME, "username_or_email")
        password_field = self.BROWSER.find_element(By.NAME, "password")
        login_button = self.wait_for(element_id="login-btn")

        # Enter invalid credentials
        username_field.send_keys("wronguser")
        password_field.send_keys("wrongpassword")
        login_button.click()

        # Check if redirected URL is the expected failure URL
        self.assertIn(reverse("accounts:login"), self.BROWSER.current_url)


    def test_login_business_with_valid_credentials(self):
        """Test login using valid credentials"""
        user = User.objects.create_user(username="testbusiness", email="biz@example.com", password="testpassword")
        Businesse.objects.create(
            name='Test Business', owner=user
            )
        self.BROWSER.get(self.live_server_url + reverse("accounts:login"))

        # Find input fields and submit button
        username_field = self.BROWSER.find_element(By.NAME, "username_or_email")
        password_field = self.BROWSER.find_element(By.NAME, "password")
        login_button = self.wait_for(element_id="login-btn")

        # Enter login details
        username_field.send_keys("testbusiness")
        password_field.send_keys("testpassword")
        login_button.click()


        # Wait for JavaScript-based redirection by checking URL change
        WebDriverWait(self.BROWSER, 10).until(
            lambda driver: driver.current_url != self.live_server_url + reverse("accounts:login")
        )

        # Check if redirected URL is the expected dashboard
        self.assertIn(reverse("lbs:dashboard"), self.BROWSER.current_url)