from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from django.contrib.auth import get_user_model
import random

User = get_user_model()

class BusinessEntity(models.Model):
    """
    Abstract base model for entities like School, Business, and AppRegistration.
    """
    unique_id = models.CharField(max_length=6, unique=True, editable=False, blank=True)  # 6-digit unique ID
    name = models.CharField(max_length=255)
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

    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = self.generate_unique_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_id():
        while True:
            unique_id = f"{random.randint(100000, 999999)}"
            if not BusinessEntity.objects.filter(unique_id=unique_id).exists():
                return unique_id

    def __str__(self):
        return f"{self.name} - {self.unique_id}"

class Transaction(models.Model):
    TRANSACTION_STATUS = (
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SUCCESSFUL', 'SUCCESSFUL'),
        ('FAILED', 'FAILED'),
    )
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)  # Polymorphic relation
    object_id = models.PositiveIntegerField()
    related_entity = GenericForeignKey('content_type', 'object_id')  # Points to School, Business, or AppRegistration
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=100, editable=False)
    payer_msisdn = models.CharField(max_length=10)
    description = models.CharField(max_length=250, null=True)
    status = models.CharField(max_length=10, choices=TRANSACTION_STATUS, default='PROCESSING')

    def __str__(self):
        return f"{self.owner} - {self.related_entity} - {self.amount}"


class Withdrawal(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SUCCESSFUL', 'Successful'),
        ('FAILED', 'Failed'),
    ]
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawals')
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)  # Polymorphic relation
    object_id = models.PositiveIntegerField()
    related_entity = GenericForeignKey('content_type', 'object_id')  # Points to School, Business, or AppRegistration
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    reference = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Withdrawal of {self.amount} by {self.owner.username} ({self.get_status_display()})"
