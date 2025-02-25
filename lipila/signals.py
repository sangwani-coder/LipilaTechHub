from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import BusinessPayLaterSetting, LipilaPromotionDiscount
from CommandDesk.models import Businesse

@receiver(post_save, sender=Businesse)
def create_pay_later_settings(sender, instance, created, **kwargs):
    """
    Auto Creates a Pay Later object when a Businesse is created.
    """
    if created and not hasattr(instance, 'pay_later_settings'):
        BusinessPayLaterSetting.objects.create(business=instance, max_credit_limit=0, max_purchases=0)


@receiver(post_save, sender=Businesse)
def create_promotion_discount(sender, instance, created, **kwargs):
    """
    Auto Creates a Discount object when a Businesse is created.
    """
    if created and not hasattr(instance, 'promotion_discount'):
        LipilaPromotionDiscount.objects.create(business=instance, value=0, discount_type='fixed')
