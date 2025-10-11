from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import LipilaPromotionDiscount
from commanddesk.models import Business


@receiver(post_save, sender=Business)
def create_promotion_discount(sender, instance, created, **kwargs):
    """
    Auto Creates a Discount object when a Business is created.
    """
    if created and not hasattr(instance, 'promotion_discount'):
        LipilaPromotionDiscount.objects.create(business=instance, value=0, discount_type='fixed')
