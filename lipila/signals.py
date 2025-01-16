from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Businesse, BusinessPayLaterSetting

@receiver(post_save, sender=Businesse)
def create_pay_later_settings(sender, instance, created, **kwargs):
    if created and not hasattr(instance, 'pay_later_settings'):
        BusinessPayLaterSetting.objects.create(business=instance, max_credit_limit=0, max_purchases=0)
