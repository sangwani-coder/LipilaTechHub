from django.urls import reverse
from django.contrib.auth.models import User
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from .base import FunctionalTest
from lipila.models import Businesse


class LoginSeleniumTests(FunctionalTest):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=self.user,
            business_category='retail'
        )

    def tearDown(self):
        self.BROWSER.quit()

    def test_login(self):
        self.BROWSER.get(f'{self.live_server_url}/lws/login/')
        
        username_input = self.BROWSER.find_element(By.NAME, 'username_or_email')
        password_input = self.BROWSER.find_element(By.NAME, 'password')
        
        username_input.send_keys('testuser')
        password_input.send_keys('testpassword')
        password_input.send_keys(Keys.RETURN)
        
        # Wait for the dashboard page to load and check for a specific element
        WebDriverWait(self.BROWSER, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'dashboard-header'))
        )
        # Verify successful login by checking the presence of a specific element on the dashboard page
        self.assertIn('Dashboard', self.BROWSER.title)