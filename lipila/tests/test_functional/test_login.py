from django.test import TestCase

# Create your tests here.
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from unittest.mock import patch
from django.conf import settings
from lipila.models import Businesse
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from django.contrib.staticfiles.testing import StaticLiveServerTestCase


class LoginSeleniumTests(StaticLiveServerTestCase):
    def setUp(self):
        self.browser = webdriver.Firefox()
        self.user = User.objects.create_user(username='testuser', password='testpassword')

    def tearDown(self):
        self.browser.quit()

    def test_login(self):
        self.browser.get(f'{self.live_server_url}/login/')
        
        username_input = self.browser.find_element(By.NAME, 'username_or_email')
        password_input = self.browser.find_element(By.NAME, 'password')
        
        username_input.send_keys('testuser')
        password_input.send_keys('testpassword')
        password_input.send_keys(Keys.RETURN)
        
        # Wait for the dashboard page to load and check for a specific element
        WebDriverWait(self.browser, 10).until(
            EC.presence_of_element_located((By.ID, 'dashboard'))
        )
        
        # Verify successful login by checking the presence of a specific element on the dashboard page
        self.assertIn('Dashboard', self.browser.title)