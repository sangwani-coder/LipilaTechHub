from django.db import models
from CommandDesk.models import BusinessEntity
import random

class Businesse(BusinessEntity):
    BUSINESS_CATEGORY = (
        ("school", "School"),
        ("restaurant", "Restaurant"),
        ("retail", "Retail"),
        ("service", "Service"),
        ("grocery", "Grocery"),
        ("finance", "Finance"),
        ("other", "Other"),
    )
    category = models.CharField(max_length=20, choices=BUSINESS_CATEGORY)
    
    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = Businesse.objects.generate_unique_id()
        super().save(*args, **kwargs)


class Product(models.Model):
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    stock = models.PositiveIntegerField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    
    def save(self, *args, **kwargs):
        if not self.business:
            raise ValueError("Product must belong to a business")
        super().save(*args, **kwargs)


class PosTransaction(models.Model):
    receipt_number = models.CharField(max_length=100, blank=True, null=True, unique=True)
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=Product.CURRENCY, default="ZMW")
    created_at = models.DateTimeField(auto_now_add=True)
    item = models.jsonfield.JSONField(blank=True, null=True)
    
    def save(self, *args, **kwargs):
        if not self.business:
            raise ValueError("Transaction must belong to a business")
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.business.name} - {self.amount} {self.currency}"
    
    class Meta:
        ordering = ["-created_at"]


    # Generate random receipt
    def generate_receipt_number(self):
        while True:
            receipt_number = f"{random.randint(100000, 999999)}"
            if not self.PosTransaction.objects.filter(receipt_number=receipt_number).exists():
                return receipt_number
