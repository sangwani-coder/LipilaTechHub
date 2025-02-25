from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from CommandDesk.models import Businesse, Customer

User = get_user_model()

class CustomerViewsTestCase(TestCase):
    def setUp(self):
        """Setup common test data"""
        self.user = User.objects.create_user(username="testuser", password="password")
        self.business = Businesse.objects.create(name="Test Business", owner=self.user)
        self.customer = Customer.objects.create(
            business=self.business, first_name="John Doe", last_name="john@example.com"
        )
        self.client.login(username="testuser", password="password")

    def test_customer_create_get(self):
        """Test GET request to customer create view (should return form)"""
        response = self.client.get(reverse("customer_create"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/customer_add.html")

    def test_customer_create_post_valid(self):
        """Test POST request to create a customer with valid data"""
        response = self.client.post(
            reverse("customer_create"),
            {"first_name": "New Customer", "last_name": "Last Name"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Customer.objects.filter(first_name="New Customer").exists())

    def test_customer_create_post_invalid(self):
        """Test POST request with invalid data (empty name)"""
        response = self.client.post(reverse("customer_create"), {"first_name": ""})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Customer.objects.filter(first_name="").exists())

    def test_customer_detail_view(self):
        """Test customer detail view"""
        response = self.client.get(reverse("customer_detail", args=[self.customer.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/customer_detail.html")

    def test_customer_edit_get(self):
        """Test GET request to edit a customer"""
        response = self.client.get(reverse("customer_edit", args=[self.customer.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/customer_edit.html")

    def test_customer_edit_post_valid(self):
        """Test POST request to update a customer with valid data"""
        response = self.client.post(
            reverse("customer_edit", args=[self.customer.id]),
            {"first_name": "Updated Name", "last_name":"New Name", "email": "updated@example.com"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.first_name, "Updated Name")
        self.assertEqual(self.customer.last_name, "New Name")
        self.assertEqual(self.customer.email, "updated@example.com")

    def test_customer_list_view(self):
        """Test customer list view"""
        response = self.client.get(reverse("customer_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commanddesk/customers_list.html")
        self.assertContains(response, self.customer.first_name)

    def test_customer_create_requires_login(self):
        """Ensure login is required for customer creation"""
        self.client.logout()
        response = self.client.get(reverse("customer_create"), follow=True)
        self.assertRedirects(response, "/lbs/login/?next=%2Flbs%2Fcustomers%2Fcreate%2F")  # Adjust if needed

    def test_customer_edit_requires_correct_user(self):
        """Ensure another user cannot edit a different user's customer"""
        new_user = User.objects.create_user(username="otheruser", password="password")
        self.client.login(username="otheruser", password="password")
        response = self.client.post(
            reverse("customer_edit", args=[self.customer.id]),
            {"name": "Hacked Name"},
        )
        self.customer.refresh_from_db()
        self.assertNotEqual(self.customer.first_name, "Hacked Name")  # Shouldn't update

