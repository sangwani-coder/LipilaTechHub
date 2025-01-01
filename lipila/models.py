from django.db import models
from CommandDesk.models import BusinessEntity



class Businesse(BusinessEntity):
    BUSINESS_CATEGORY = (
        ("school", "School"),
        ("restaurant", "Restaurant"),
        ("retail", "Retail"),
        ("service", "Service"),
        ("grocery", "Grocery"),
        ("other", "Other"),
    )
    business_category = models.CharField(max_length=20, choices=BUSINESS_CATEGORY)
            