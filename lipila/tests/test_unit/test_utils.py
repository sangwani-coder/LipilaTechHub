from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils.timezone import now
from unittest.mock import patch
from unittest import skip

from lipila.utils import get_user_business, apply_discount, update_discount_usage_count
from lipila.models import LipilaPromotionDiscount as Discount
from CommandDesk.models import Businesse


class TestApplyDiscount(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user', password='password')
        self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=self.user,
            category='retail'
        )

    def test_update_discount_usage_count(self):
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="percentage"
        discount.value=10
        discount.start_time=now()
        discount.end_time=now() + timedelta(hours=1)
        discount.max_purchases=10
        discount.update_usage_count()
        self.assertEqual(discount.usage_count, 1)

    def test_apply_discount_percentage(self):
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="percentage"
        discount.value=10
        discount.start_time=now()
        discount.end_time=now() + timedelta(days=1)
        discount.max_purchases=10
        discount.save()
       
        total_payment = Decimal(100)
        updated_total, discount, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(90))
        self.assertTrue(applied)
        

    # @skip("This test is failing because the code is not implemented properly")
    def test_apply_discount_on_wednesday(self):
        # Calculate a date that is a Wednesday
        current_day = now()
        days_until_wednesday = (2 - current_day.weekday()) % 7  # 2 corresponds to Wednesday
        mocked_wednesday = current_day + timedelta(days=days_until_wednesday)

        discount = Discount.objects.get(business=self.business)
        discount.discount_type="percentage"
        discount.value=10
        discount.start_time=now()
        discount.end_time=mocked_wednesday + timedelta(days=1)
        discount.active_days='Wednesday','Saturday'
        discount.max_purchases=10
        discount.save()
        # Patch the current day to be Wednesday
        with patch('django.utils.timezone.now', return_value=mocked_wednesday):
            total_payment = Decimal(100)
            updated_total, discount, applied = apply_discount(self.business, total_payment)

            self.assertEqual(updated_total, Decimal(90))
            self.assertTrue(applied)

    def test_apply_discount_fixed(self):
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="fixed"
        discount.value=10
        discount.start_time=now()
        discount.save()

        total_payment = Decimal(100)
        updated_total, discount, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(90))
        self.assertTrue(applied)

    def test_apply_discount_exceeds_total_payment(self):
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="fixed"
        discount.value=100
        discount.start_time=now()
        discount.end_time=now() + timedelta(days=1)
        discount.save()

        total_payment = Decimal(30)
        updated_total, discount, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(0))
        self.assertTrue(applied)
       
    def test_apply_discount_inactive(self):
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="percentage"
        discount.value=10
        discount.start_time=now() - timedelta(days=2)
        discount.end_time=now() - timedelta(days=1)
        discount.save()
      
        total_payment = Decimal(100)
        updated_total, discount, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertFalse(applied)

    def test_apply_discount_exceeds_max_purchases(self):
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="percentage"
        discount.value=10
        discount.start_time=now()
        discount.end_time=now() + timedelta(days=1)
        discount.max_purchases=1
        discount.usage_count=1
        discount.save()
        
        total_payment = Decimal(100)
        updated_total, discount, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertFalse(applied)

    def test_apply_discount_invalid(self):
        user = User.objects.create_user(username='user1', password='password')
        business = Businesse.objects.create(
            name='Business',
            unique_id='123451',
            owner=user,
            category='retail'
        )
        discount = Discount.objects.get(business=self.business)
        discount.discount_type="percentage"
        discount.value=10
        discount.start_time=now() + timedelta(days=1)
        discount.end_time=now() + timedelta(days=2)
        discount.save()
        

        total_payment = Decimal(100)
        updated_total, discount, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertFalse(applied)

    def test_apply_discount_no_discount(self):
        Discount.objects.get(business=self.business).delete()
        total_payment = Decimal(100)
        updated_total, discount, applied = apply_discount(self.business, total_payment)

        self.assertEqual(updated_total, Decimal(100))
        self.assertFalse(applied)

class GetUserBusinessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user', password='password')
       
        self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='111111',
            owner=self.user,
            category='retail'
        )


    def test_get_user_business(self):
        business = get_user_business(self.user)
        self.assertIsNotNone(business)
        self.assertEqual(business, self.business)

    def test_get_user_business_none(self):
        user = User.objects.create_user(username='user1', password='password')
        business = get_user_business(user)
        self.assertIsNone(business)