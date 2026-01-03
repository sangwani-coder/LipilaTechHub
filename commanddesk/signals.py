from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.conf import settings


superuser_name = settings.ADMIN_USER_NAME
superuser_email = settings.ADMIN_USER_EMAIL
superuser_pass = settings.ADMIN_USER_PASSWORD

@receiver(post_migrate)
def create_superuser(sender, **kwargs):
    User = get_user_model()
    if not User.objects.filter(username=superuser_name).exists():
        User.objects.create_superuser(superuser_name, superuser_name, superuser_pass)
