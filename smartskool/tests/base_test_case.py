from django.test import TestCase
from rest_framework.test import APIClient
from django.contrib.auth.models import User
from smartskool.models import School

class BaseTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.Base_url = 'http://localhost:8000/smartskool/'
        self.user = User.objects.create_user(username="testuser", password="password123", email="testuser@example.com")
        self.school = School.objects.create(name="Test School", address="123 Street", phone="1234567890", email="school@example.com", owner=self.user)
