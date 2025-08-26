from django.test import TestCase    
from commanddesk.models import Businesse
from django.contrib.auth import get_user_model
User = get_user_model()

class BaseTestCase(TestCase):
    """
    Base test case for tests that require a database connection.
    """
    @classmethod
    def setUpClass(cls):
        # Add initial data to the database
        cls.user = User.objects.create_user(username='testuser', password='testpassword',)
        cls.user1 = User.objects.create_user(username='testuser1', password='testpassword',)
        cls.business = Businesse.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=cls.user,
            category='retail'
        )
        
    @classmethod
    def tearDownClass(cls):
        # Clear the database
        User.objects.all().delete()
        Businesse.objects.all().delete()