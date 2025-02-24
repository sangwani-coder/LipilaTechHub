"""
Tests the CRUD operations on a customer object
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from CommandDesk.models import Customer, Businesse
from .factory import Factory

class CreateCustomerTest(TestCase):
	"""
	Tests the creation of a Customer object
	"""
	def setUp(self):
		self.url = reverse('customer_create')
		self.Client =  Client()


	def test_create_customer_valid(self):
		customer_data = {
			'business': Factory.business,
			'first_name':'test_name',
			'last_name':'last_name',
			'email': ''
			'phone':''
			'address':''
			}
		response = self.client.post(self.url, customer_data)
		self.assertEqual(response.status_code, 200)
		self.assertTemplateUsed("commanddesk/customer_add.html")
		self.assertEqual(len(Factory.business.customers), 1)


class UpdateCustomerTest(TestCase):
	"""
	Tests the editing of an Customer data
	"""
	self.url = reverse('customer_edit')
	self.Client =  Client()


class DetailCustomerTest(TestCase):
	"""
	Tests the listing of a Customer details
	"""
	self.url = reverse('customer_detail')
	self.Client =  Client()


class ListCustomersTest(TestCase):
	"""
	Tests the listing of all Customers of a business
	"""
	self.url = reverse('customer_list')
	self.Client =  Client()