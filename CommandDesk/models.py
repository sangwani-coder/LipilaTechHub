from django.db import models
from django.contrib.auth.models import User
from smartskool.models import Payment, Loan
from django.db import models
from django.conf import settings
from lipila.models import Businesse

class Bill(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('OVERDUE', 'Overdue'),
    ]

    business = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='bills')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    due_date = models.DateField()
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reference = models.CharField(max_length=50, unique=True)  # Unique bill reference

    def __str__(self):
        return f"Bill of {self.amount} for {self.client.username} ({self.get_status_display()})"

    class Meta:
        ordering = ['-created_at']


class Transaction(models.Model):
    """
    Records individual payments made towards a Payment.
    """
    TRANSACTION_STATUS = (
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SUCCESSFUL', 'SUCCESSFUL'),
        ('FAILED', 'FAILED'),
        )
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='transactions')
    smartskool_payment = models.ForeignKey(
        Payment, on_delete=models.SET_NULL, null=True, related_name='transactions')
    smartskool_loan = models.ForeignKey(
        Loan, on_delete=models.SET_NULL, null=True, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    # e.g., Receipt or Transaction ID
    reference = models.CharField(max_length=100, editable=False)
    description = models.CharField(max_length=250, null=True)
    payer_msisdn = models.CharField(max_length=100)
    payer = models.CharField(max_length=100, null=True)
    wallet_type = models.CharField(max_length=100)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS, default='PROCESSING')

    def __str__(self):
        return f"{self.owner} - {self.payer} - {self.amount}"
    
    def get_formatted_date(self):
        """
        Returns the DateTimeField formatted as 'YYYY-MM-DD', matching the regex /^\d{4}-\d{2}-\d{2}$/
        """
        if self.date:
            return self.date.strftime("%Y-%m-%d")
        return None

    def save(self, *args, **kwargs):
        if int(self.amount) <= 20:
            raise ValueError("Transaction amount must be greater than 20.")

        super().save(*args, **kwargs)


class Withdrawal(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SUCCESSFUL', 'Successful'),
        ('FAILED', 'Failed'),
    ]

    owner = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='withdrawals'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    reference = models.CharField(max_length=50, unique=True)  # Unique transaction ID/reference
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Withdrawal of {self.amount} by {self.owner.username} ({self.get_status_display()})"

    class Meta:
        ordering = ['-created_at']
