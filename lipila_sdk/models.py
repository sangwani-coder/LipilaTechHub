from django.db import models
from django.contrib.auth.models import User
from CommandDesk.models import BusinessEntity
import uuid


class AppRegistration(BusinessEntity):
    api_key = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    is_verified = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = AppRegistration.objects.generate_unique_id()
        super().save(*args, **kwargs)