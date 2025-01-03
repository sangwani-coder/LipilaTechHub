from django.test import TestCase
from django.contrib.auth.models import User
from lipila.models import Businesse
from smartskool.models import School, LoanVendor
from lipila.utils import get_user_business


class GetUserBusinessTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='user1', password='password')
        self.user2 = User.objects.create_user(username='user2', password='password')
        self.user3 = User.objects.create_user(username='user3', password='password')
        self.user4 = User.objects.create_user(username='user4', password='password')

        self.school = School.objects.create(
            name='Test School',
            unique_id='123456',
            owner=self.user1,
            school_category='primary'
        )

        self.loan_vendor = LoanVendor.objects.create(
            name='Test Loan Vendor',
            unique_id='654321',
            owner=self.user2,
            vendor_category='tuition',
            min_loan_amount=1000,
            max_loan_amount=10000,
        )

        self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='111111',
            owner=self.user3,
            business_category='retail'
        )

    def test_get_user_business_school(self):
        business = get_user_business(self.user1)
        self.assertIsNotNone(business)
        self.assertEqual(business, self.school)

    def test_get_user_business_loan_vendor(self):
        business = get_user_business(self.user2)
        self.assertIsNotNone(business)
        self.assertEqual(business, self.loan_vendor)

    def test_get_user_business_businesse(self):
        business = get_user_business(self.user3)
        self.assertIsNotNone(business)
        self.assertEqual(business, self.business)

    def test_get_user_business_none(self):
        business = get_user_business(self.user4)
        self.assertIsNone(business)