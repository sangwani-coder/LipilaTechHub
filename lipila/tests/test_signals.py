from django.test import TestCase
from CommandDesk.models import Businesse
from lipila.models import BusinessPayLaterSetting, LipilaPromotionDiscount
from .base import BaseTestCase

class BusinessSignalsTest(BaseTestCase):
    def test_create_pay_later_settings(self):
        """Test that creating a Businesse automatically creates BusinessPayLaterSetting."""

        self.assertTrue(
            BusinessPayLaterSetting.objects.filter(business=self.business).exists(),
            "BusinessPayLaterSetting was not created automatically"
        )

    def test_create_promotion_discount(self):
        """Test that creating a Businesse automatically creates LipilaPromotionDiscount."""
        self.assertTrue(
            LipilaPromotionDiscount.objects.filter(business=self.business).exists(),
            "LipilaPromotionDiscount was not created automatically"
        )

    def test_signals_create_only_one_instance(self):
        """Test that signals do not create multiple related instances."""

        self.assertEqual(
            BusinessPayLaterSetting.objects.filter(business=self.business).count(),
            1,
            "More than one BusinessPayLaterSetting was created"
        )

        self.assertEqual(
            LipilaPromotionDiscount.objects.filter(business=self.business).count(),
            1,
            "More than one LipilaPromotionDiscount was created"
        )
