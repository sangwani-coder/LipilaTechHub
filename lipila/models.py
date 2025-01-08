from django.db import models
from CommandDesk.models import BusinessEntity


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