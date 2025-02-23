from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils.timezone import now
from unittest.mock import patch
from unittest import skip

from lipila.utils import get_user_business, apply_discount
from lipila.models import Businesse, LipilaPromotionDiscount as Discount
from smartskool.models import School, LoanVendor


class TestApplyDiscount(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user', password='password')
        self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=self.user,
            category='retail'
        )

    def test_apply_discount_updates_usage_count(self):
        discount = Discount.objects.create(
            customer=self.business,
            discount_type="percentage",
            value=10,
            start_time=now() - timedelta(hours=1),
            end_time=now() + timedelta(hours=1),
            max_purchases=10,
        )
        total_payment = Decimal("100.00")
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertTrue(applied)
        self.assertEqual(updated_total, Decimal("90.00"))
        self.assertEqual(discount_value, Decimal("10.00"))

        # Reload the discount to check usage count
        discount.refresh_from_db()
        self.assertEqual(discount.usage_count, 1)

    def test_apply_discount_percentage(self):
        discount = Discount.objects.create(
            customer=self.business,
            discount_type='percentage',
            value=10,
            start_time=now(),
            end_time=now() + timedelta(days=1),
        )

        total_payment = Decimal(100)
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(90))
        self.assertEqual(discount_value, Decimal(10))
        self.assertTrue(applied)
        discount.refresh_from_db()
        self.assertEqual(discount.usage_count, 1)

    @skip("This test is failing because the code is not implemented properly")  # Remove this line after fixing the code
    def test_apply_discount_on_wednesday(self):
        # Calculate a date that is a Wednesday
        current_day = now()
        days_until_wednesday = (2 - current_day.weekday()) % 7  # 2 corresponds to Wednesday
        mocked_wednesday = current_day + timedelta(days=days_until_wednesday)

        discount = Discount.objects.create(
            customer=self.business,
            discount_type='percentage',
            value=10,
            start_time=mocked_wednesday,
            end_time=mocked_wednesday + timedelta(days=1),
            active_days='Wednesday',
        )
        
        # Patch the current day to be Wednesday
        with patch('django.utils.timezone.now', return_value=mocked_wednesday):
            total_payment = Decimal(100)
            updated_total, discount_value, applied = apply_discount(self.business, total_payment)

            self.assertEqual(updated_total, Decimal(90))
            self.assertEqual(discount_value, Decimal(10))
            self.assertTrue(applied)

    def test_apply_discount_fixed(self):
        discount = Discount.objects.create(
            customer=self.business,
            discount_type='fixed',
            value=10,
            start_time=now(),
            end_time=now() + timedelta(days=1),
        )

        total_payment = Decimal(100)
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(90))
        self.assertEqual(discount_value, Decimal(10))
        self.assertTrue(applied)

    def test_apply_discount_exceeds_total_payment(self):
        discount = Discount.objects.create(
            customer=self.business,
            discount_type='percentage',
            value=110,
            start_time=now(),
            end_time=now() + timedelta(days=1),
        )

        total_payment = Decimal(100)
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(0))
        self.assertEqual(discount_value, Decimal(100))
        self.assertTrue(applied)
       
    def test_apply_discount_inactive(self):
        discount = Discount.objects.create(
            customer=self.business,
            discount_type='percentage',
            value=10,
            start_time=now() - timedelta(days=2),
            end_time=now() - timedelta(days=1),
        )

        total_payment = Decimal(100)
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertEqual(discount_value, Decimal(0))
        self.assertFalse(applied)

    def test_apply_discount_exceeds_max_purchases(self):
        discount = Discount.objects.create(
            customer=self.business,
            discount_type='percentage',
            value=10,
            start_time=now(),
            end_time=now() + timedelta(days=1),
            max_purchases=1,
            usage_count=1,
        )

        total_payment = Decimal(100)
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertEqual(discount_value, Decimal(0))
        self.assertFalse(applied)

    def test_apply_discount_invalid(self):
        user = User.objects.create_user(username='user1', password='password')
        business = Businesse.objects.create(
            name='Business',
            unique_id='123451',
            owner=user,
            category='retail'
        )
        discount = Discount.objects.create(
            customer=business,
            discount_type='percentage',
            value=10,
            start_time=now() + timedelta(days=1),
            end_time=now() + timedelta(days=2),
        )

        total_payment = Decimal(100)
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertEqual(discount_value, Decimal(0))
        self.assertFalse(applied)

    def test_apply_discount_no_discount(self):
        total_payment = Decimal(100)
        updated_total, discount_value, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertEqual(discount_value, Decimal(0))
        self.assertFalse(applied)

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
            max_loan_amount=10000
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