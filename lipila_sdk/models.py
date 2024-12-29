from django.db import models
from django.contrib.auth.models import User
import uuid

class AppRegistration(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='apps')
    name = models.CharField(max_length=255)
    api_key = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_authorized = models.BooleanField(default=False)

    def __str__(self):
        return self.name