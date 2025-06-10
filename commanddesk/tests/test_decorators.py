from django.test import TestCase, RequestFactory
from django.contrib.auth.models import AnonymousUser, User
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.http import HttpResponse
from django.urls import reverse
from django.http import HttpResponse
from unittest import skip
from commanddesk.models import Businesse
from commanddesk.decorators import custom_login_required, premium_account_required


class PremiumUserRequiredTest(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.user1 = User.objects.create_user(username="testuser1", password="testpass")
        self.premium_business = Businesse.objects.create(owner=self.user, is_premium=True)
        self.non_premium_business = Businesse.objects.create(owner=self.user1, is_premium=False)

    def test_premium_user_access(self):
        """Test that a user with a premium business account can access the view."""
        # Create a simple view function to decorate
        def test_view(request):
            return HttpResponse("Premium User View")

        # Decorate the view
        decorated_view = premium_account_required(test_view)

        # Create a request with an authenticated premium user
        request = self.factory.get("/premium-view/")
        request.user = self.user

        # Add session middleware to the request
        session_middleware = SessionMiddleware(lambda req: None)
        session_middleware.process_request(request)
        request.session.save()

        # Add message middleware to the request
        message_middleware = MessageMiddleware(lambda req: None)
        message_middleware.process_request(request)

        # Call the decorated view
        response = decorated_view(request)

        # Assert that the view is accessible
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "Premium User View")

    def test_non_premium_user_access(self):
        """Test that a user with a non-premium business account is redirected with an error message."""
        # Create a simple view function to decorate
        def test_view(request):
            return HttpResponse("Premium User View")

        # Decorate the view
        decorated_view = premium_account_required(test_view)

        # Create a request with an authenticated non-premium user
        request = self.factory.get("/premium-view/")
        request.user = self.user1
        self.non_premium_business.save()  # Ensure the user has a non-premium business
        
        # Add session middleware to the request
        session_middleware = SessionMiddleware(lambda req: None)
        session_middleware.process_request(request)
        request.session.save()

        # Add message middleware to the request
        message_middleware = MessageMiddleware(lambda req: None)
        message_middleware.process_request(request)

        # Call the decorated view
        response = decorated_view(request)

        # Assert that the user is redirected to the

class CustomLoginRequiredDecoratorTests(TestCase):
    """
    Test the custom_login_required decorator.
    """
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(username="testuser", password="testpass123")
        self.factory = RequestFactory()

    def test_authenticated_user(self):
        """Test that an authenticated user can access the decorated view."""
        # Create a simple view function to decorate
        def test_view(request):
            return HttpResponse("Authenticated User View")

        # Decorate the view
        decorated_view = custom_login_required(test_view)

        # Create a request with an authenticated user
        request = self.factory.get("/protected-view/")
        request.user = self.user

        # Call the decorated view
        response = decorated_view(request)

        # Assert that the view was called and returned the expected response
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "Authenticated User View")

    def test_unauthenticated_user(self):
        """Test that an unauthenticated user is redirected to the login page with a message and next URL."""
        # Create a simple view function to decorate
        def test_view(request):
            return HttpResponse("Authenticated User View")

        # Decorate the view
        decorated_view = custom_login_required(test_view)

        # Create a request with an unauthenticated user
        request = self.factory.get("/protected-view/")
        request.user = AnonymousUser()

        # Add session middleware to the request
        session_middleware = SessionMiddleware(lambda req: None)
        session_middleware.process_request(request)
        request.session.save()

        # Add message middleware to the request
        message_middleware = MessageMiddleware(lambda req: None)
        message_middleware.process_request(request)

        # Call the decorated view
        response = decorated_view(request)

        # Assert that the user is redirected to the login page
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

        # Assert that the `next` parameter is included in the redirect URL
        self.assertIn("/lbs/login/?next=%2Fprotected-view%2F", response.url)

        # Assert that the message was added
        messages = list(request._messages)  # Access messages from the request
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "You must log in to access this page.")


