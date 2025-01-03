from django.contrib.auth.models import User
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from .base import FunctionalTest
from lipila.models import Businesse


class NavigationLinksSeleniumTests(FunctionalTest):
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

    def login(self):
        self.BROWSER.get(f'{self.live_server_url}/biz/login/')
        
        username_input = self.BROWSER.find_element(By.NAME, 'username_or_email')
        password_input = self.BROWSER.find_element(By.NAME, 'password')
        
        username_input.send_keys('testuser')
        password_input.send_keys('testpassword')
        password_input.send_keys(Keys.RETURN)
        
        # Wait for the dashboard page to load
        WebDriverWait(self.BROWSER, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'dashboard-header'))
        )

    def test_navigation_links(self):
        self.login()

        # Define the navigation links and their expected page titles
        nav_links = [
            ('Home', 'Dashboard'),
            ('Collect', 'Bill Collection'),
            ('Transactions', 'Transaction History'),
            ('Contact us', 'Contact Us'),
            ('Billing', 'Billing'),
            ('SDK', 'SDK Console'),
            ('Logout', 'Logout')
        ]

        for link_text, expected_title in nav_links:
            nav_link = self.BROWSER.find_element(By.XPATH, f"//li/a[text()='{link_text}']")
            nav_link.click()
            
            # Wait for the new page to load and check the title
            WebDriverWait(self.BROWSER, 10).until(
                EC.title_contains(expected_title)
            )
            self.assertIn(expected_title, self.BROWSER.title)