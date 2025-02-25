"""
Tests the CRUD operations on a customer object
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from CommandDesk.models import Customer, Businesse



class CustomerManagementTest(TestCase):
	"""
	Tests the creation of a Customer object
	"""
	def setUp(self):
		self.url = reverse('customer_create')
		self.Client =  Client()
		self.user = User.objects.create_user(username='test', password='testpassword')
		self.business = Businesse.objects.create(name='Test Business', unique_id='123456',owner=self.user,category='retail')
		self.customer = Customer.objects.create(business=self.business, first_name='test', last_name='last')
		self.client.force_login(self.user)

	def test_create_customer_valid(self):
		customer_data = {
			'first_name':'test_name',
			'last_name':'last_name',
			'email': '',
			'phone':'',
			'address':'',
			}
		response = self.client.post(self.url, customer_data)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(Customer.objects.count(), 2)
		self.assertEqual(Customer.objects.get(id=2).first_name, 'test_name')


	def test_edit_customer_valid(self):
		url = reverse('customer_edit', args=[self.customer.id])
		customer_data = {
			'first_name':'first_name_edit',
			'last_name':'last_name_edit',
			'email': 'email@im.io',
			'phone':'0556600033',
			'address':'testaddress',
			}
		response = self.client.post(url, customer_data)
		self.assertEqual(response.status_code, 302)
		self.customer.refresh_from_db()
		self.assertEqual(self.customer.first_name, 'first_name_edit')
		self.assertEqual(self.customer.last_name, 'last_name_edit')
		self.assertNotEqual(self.customer.email, '')
		self.assertNotEqual(self.customer.phone, '')
		self.assertNotEqual(self.customer.address, '')


	def test_list_customer_detail(self):
		url = reverse('customer_detail', self.customer.id)
		response = self.client.get(url, self.customer.id)

		self.assertEqual(response.status_code, 200)
		self.assertTemplateUsed('commanddesk/customer_detail.html')