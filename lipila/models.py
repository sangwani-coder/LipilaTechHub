from django.db import models
from django.contrib.auth.models import User
import random


class Business(models.Model):
    business_id = models.CharField(
        max_length=6, unique=True, editable=False, blank=True)  # 6-digit unique ID
    business_name = models.CharField(max_length=255)
    business_address = models.TextField()
    business_phone = models.CharField(max_length=15)
    business_email = models.EmailField()
    # The main admin/owner of the business
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="businesss", verbose_name="Administrator")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.business_name} - {self.business_id}"

    def save(self, *args, **kwargs):
        if not self.business_id:
            self.business_id = self.generate_unique_business_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_business_id():
        while True:
            business_id = f"{random.randint(100000, 999999)}"
            if not Business.objects.filter(business_id=business_id).exists():
                return business_id
            

class Transaction(models.Model):
    """
    Records individual payments made towards a Payment.
    """
    TRANSACTION_STATUS = (
        ('PENDING', 'PENDING'),
        ('SUCCESSFUL', 'SUCCESSFUL'),
        ('FAILED', 'FAILED'),
        )
    owner = models.ForeignKey(
        Business, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    date = models.DateTimeField(auto_now_add=True)
    # e.g., Receipt or Transaction ID
    reference = models.CharField(max_length=100, editable=False)
    payer_msisdn = models.CharField(max_length=100)
    payer = models.CharField(max_length=100, null=True)
    wallet_type = models.CharField(max_length=100)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS, default='PENDING')

    def __str__(self):
        return f"{self.payment} - {self.payer}"
    
    def get_formatted_date(self):
        """
        Returns the DateTimeField formatted as 'YYYY-MM-DD', matching the regex /^\d{4}-\d{2}-\d{2}$/
        """
        if self.date:
            return self.date.strftime("%Y-%m-%d")
        return None

    def save(self, *args, **kwargs):
        if self.amount <= 20:
            raise ValueError("Transaction amount must be greater than 20.")

        super().save(*args, **kwargs)