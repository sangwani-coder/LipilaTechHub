from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from api.models import WALLET_TYPE
from django.contrib.auth import get_user_model
import random
import uuid
from django.utils.translation import gettext_lazy as _
from django.utils.timezone import now
from .globals import PROVINCES, DISTRICTS

User = get_user_model()

class BaseEntityManager(models.Manager):
    def generate_unique_id(self):
        while True:
            unique_id = f"{random.randint(100000, 999999)}"
            if not self.model.objects.filter(unique_id=unique_id).exists():
                return unique_id
            
class BusinessEntity(models.Model):
    """
    Abstract base model for entities like School, Business, and AppRegistration.
    """
    objects = BaseEntityManager()
    unique_id = models.CharField(max_length=6, unique=True, editable=False, blank=True)  # 6-digit unique ID
    name = models.CharField(max_length=255)
    district = models.CharField(max_length=100, choices=DISTRICTS, blank=True, null=True)
    province = models.CharField(max_length=100, choices=PROVINCES, blank=True, null=True)
    address = models.TextField()
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    website = models.URLField(blank=True, null=True)
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="%(class)s_entities", verbose_name="Administrator"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
    
    def __str__(self):
        return f"{self.name} - {self.unique_id}"


class Collection(models.Model):
    TRANSACTION_STATUS = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('successful', 'Successful'),
        ('failed', 'Failed'),
    )
    COLLECTION_TYPE = (
        ('lpn', 'Lipila Pay Now'),
        ('lpl', 'Lipila Pay Later'),
    )
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    payer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='pay_outs')
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)  # Polymorphic relation
    object_id = models.PositiveIntegerField()
    related_entity = GenericForeignKey('content_type', 'object_id')  # Points to School, Business, or AppRegistration
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=100, editable=False)
    payer_msisdn = models.CharField(max_length=10)
    description = models.CharField(max_length=250, null=True, blank=True)
    status = models.CharField(max_length=10, choices=TRANSACTION_STATUS, default='pending')
    collection_type = models.CharField(max_length=10, choices=COLLECTION_TYPE, default='lpn')

    def __str__(self):
        return f"{self.owner} - {self.related_entity} - {self.amount}"
    
    def save(self, *args, **kwargs):
        # Check if the collection status is 'successful'
        if self.status == 'successful':
            # Update user's balance
            balance, created = Balance.objects.get_or_create(user=self.owner)
            balance.total_collections += self.amount
            balance.available_balance += self.amount
            balance.save()
        super().save(*args, **kwargs)


class Balance(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='balance')
    total_collections = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    available_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}: Available {self.available_balance}, Total {self.total_collections}"


class Withdrawal(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('successful', 'Successful'),
        ('failed', 'Rejected'),
    ]
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawals')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    account_number = models.CharField(max_length=10)
    reference = models.CharField(max_length=50, unique=True)
    wallet_type = models.CharField(
        max_length=10, choices=WALLET_TYPE) # airtel  or mtn, in future visa etc
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Withdrawal of {self.amount} by {self.owner.username} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        if self.status == 'successful':
            balance = Balance.objects.get(user=self.owner)
            if balance.available_balance < self.amount:
                raise ValueError("Insufficient balance for withdrawal.")
            # Deduct the amount from the available balance
            balance.available_balance -= self.amount
            balance.save()
        super().save(*args, **kwargs)


class Bill(BusinessEntity):
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reference = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    from_date = models.DateField()
    to_date = models.DateField()
    status = models.CharField(max_length=10, choices=[('pending', 'Pending'), ('paid', 'Paid')], default='pending')

    def __str__(self):
        return f"{self.name} - {self.amount}"
    
    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"BL{random.randint(100000, 999999)}"
        super().save(*args, **kwargs)


class Disbursement(models.Model):
    TRANSACTION_STATUS = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('successful', 'Successful'),
        ('failed', 'Failed'),
    )
    payer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='paidout')
    withdraw = models.ForeignKey(Withdrawal, on_delete=models.CASCADE, related_name='payouts')
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=100, editable=False)
    account_number = models.CharField(max_length=10)
    description = models.CharField(max_length=250, null=True)
    status = models.CharField(max_length=10, choices=TRANSACTION_STATUS, default='pending')

    def __str__(self):
        return f"{self.owner} - {self.account} - {self.amount}"
    

class Invoice(models.Model):
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )
    class InvoiceStatus(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        PAID = 'PAID', _('Paid')
        CANCELLED = 'CANCELLED', _('Cancelled')
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    invoice_number = models.CharField(max_length=12, unique=True, editable=False)  # User-friendly number
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='invoices')
     # Generic foreign key fields
    bill_to_content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True)
    bill_to_object_id = models.PositiveIntegerField()
    bill_to = GenericForeignKey('bill_to_content_type', 'bill_to_object_id')
    name = models.CharField(max_length=255, verbose_name='Invoice Title')
    description = models.TextField(blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    due_date = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=InvoiceStatus.choices, default=InvoiceStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.name} - {self.amount} {self.currency}"

    @property
    def is_overdue(self):
        return self.due_date and now() > self.due_date and self.status == self.InvoiceStatus.PENDING

    def save(self, *args, **kwargs):
        # Generate a short invoice number if it doesn't exist
        if not self.invoice_number:
            last_invoice = Invoice.objects.order_by('id').last()
            new_number = 1 if not last_invoice else last_invoice.id + 1
            self.invoice_number = f"LIP-{new_number:06d}"  # Format as LIP-000001
        super().save(*args, **kwargs)

