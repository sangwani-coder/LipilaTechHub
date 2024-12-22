from django.db import models
from django.contrib.auth.models import User
import random



class Businesse(models.Model):
    business_id = models.CharField(
        max_length=6, unique=True, editable=False, blank=True)  # 6-digit unique ID
    business_name = models.CharField(max_length=255)
    business_address = models.TextField()
    business_phone = models.CharField(max_length=15)
    business_email = models.EmailField()
    # The main admin/owner of the business
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="businesses", verbose_name="Administrator")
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
            if not Businesse.objects.filter(business_id=business_id).exists():
                return business_id
            