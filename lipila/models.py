from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.conf import settings
from commanddesk.globals import PROVINCES
from commanddesk.models import Business
from django.contrib.auth import get_user_model
User = get_user_model()


class Collection(models.Model):
    TRANSACTION_STATUS = (
    ('pending', 'pending'),
    ('successful', 'successful'),
    ('failed', 'failed'),
    ('UNKNOWN', 'UNKNOWN'),
    )

    WALLET_TYPE = (
        ('airtel', 'Airtel'),
        ('mtn', 'MTN')
    )
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='collections')
    wallet_type = models.CharField(
        max_length=10, choices=WALLET_TYPE) # airtel  or mtn, in future visa etc
    payer = models.CharField(max_length=15)  # payer Mobile number in MSISDN format
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=50, null=True, blank=True)
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS, default='pending')
    created_on = models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return f"{self.business.name} - K{self.amount} from {self.payer} on {self.created_on.strftime('%Y-%m-%d %H:%M')}"

class Withdrawal(models.Model):
    WITHDRAWAL_TYPES = (
        ('bank', 'Bank Transfer'),
        ('mobile_money', 'Mobile Money'),
    )
    WITHDRAW_INITIATOR = (
        ('user', 'User'),
        ('admin', 'Admin'),
    )
    drawer = models.ForeignKey(Business, on_delete=models.SET_NULL, related_name='withdrawals', null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=50, null=True, blank=True)
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(
        max_length=10, choices=Collection.TRANSACTION_STATUS, default='pending')
    created_on = models.DateTimeField(auto_now_add=True)
    withdrawal_type = models.CharField(max_length=20, choices=WITHDRAWAL_TYPES, default='mobile_money')
    initiated_by = models.CharField(max_length=10, choices=WITHDRAW_INITIATOR, default='user')
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_withdrawals')
    withdrawal_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    note = models.TextField(null=True, blank=True)

    def save(self):
        """Ensure withdrawal charge is calculated before saving.
        Ensure withdrawal amount does not exceed available balance.
        """
        if self.drawer:
            wallet_balance = self.drawer.wallet_balance
            if self.amount > wallet_balance:
                raise ValidationError("Withdrawal amount exceeds available wallet balance.")
            # Example: 2% withdrawal charge
            self.withdrawal_charge = (self.amount * Decimal("0.02")).quantize(Decimal("0.01"))
        super().save()

    def __str__(self):
        return f"{self.drawer.admin.username} - K{self.amount} withdrawal on {self.created_on.strftime('%Y-%m-%d %H:%M')}"


class Disbursement(models.Model):
    # Disbursement fields go here
    pass


class LipilaPromotionDiscount(models.Model):
    """
    Stores discount information for customers. Provided by lipila
    """
    DISCOUNT_TYPES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    business = models.OneToOneField(Business, on_delete=models.CASCADE, related_name='discounts')
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
    value = models.DecimalField(max_digits=6, decimal_places=2, default=0)  # e.g., 10 for 10% or 50 for K50
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    max_purchases = models.PositiveIntegerField(default=10)  # e.g., 10 purchases
    min_purchase_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_purchase_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    active_days = models.CharField(
        max_length=100, 
        null=True, 
        blank=True, 
        help_text="Comma-separated days e.g. Monday,Tuesday"
    )
    usage_count = models.PositiveIntegerField(default=0)

    def is_active(self):
        """
        Check if the discount is currently valid.
        """
        now = timezone.now()
        try:
            if self.start_time <= now and (not self.end_time or now <= self.end_time):
                if self.active_days:
                    days = [day.strip("()' ").lower() for day in self.active_days.split(',')]
                    if now.strftime("%A").lower() not in days:
                        return False
                if self.max_purchases and self.usage_count >= self.max_purchases:
                    return False
                return True
            return False
        except TypeError:
            return False
        
    def update_usage_count(self):
        """
        Update the usage count of the discount.
        """
        self.usage_count += 1
        self.save()


    def __str__(self):
        return f"{self.business.name} - {self.discount_type} ({self.value})"
