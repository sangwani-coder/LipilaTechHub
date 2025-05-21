from django.db.models.signals import post_save
from django.dispatch import receiver
from investment.models import Investment, Payout
from datetime import timedelta

@receiver(post_save, sender=Investment)
def create_initial_payout(sender, instance, created, **kwargs):
    if created:
        # Calculate first payout (adjust logic as needed)
        payout_amount = instance.calculate_initial_payout()
        
        # Create the initial payout record
        Payout.objects.create(
            investment=instance,
            amount=payout_amount,
            period_start=instance.purchase_date,
            period_end=instance.purchase_date + timedelta(days=14),  # 2 weeks later
            payment_method=instance.investor.preferred_payment_method,
            notes="Initial investment payout"
        )
