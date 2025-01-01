from django.db import models
from django.contrib.auth.models import User
from CommandDesk.models import BusinessEntity
import uuid


class AppRegistration(BusinessEntity):
    api_key = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    is_verified = models.BooleanField(default=False)