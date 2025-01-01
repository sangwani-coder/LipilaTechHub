from django.db import models
from django.contrib.auth.models import User
import uuid

class AppRegistration(models.Model):
    app_id = models.CharField(
        max_length=6, null=True, blank=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='apps')
    name = models.CharField(max_length=255)
    api_key = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_authorized = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    @staticmethod
    def generate_unique_app_id():
        while True:
            app_id = f"{random.randint(100000, 999999)}"
            if not AppRegistration.objects.filter(app_id=app_id).exists():
                return app_id