from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.conf import settings
from .models import Application
from .utils import send_application_confirmation


superuser_name = settings.ADMIN_USER_NAME
superuser_email = settings.ADMIN_USER_EMAIL
superuser_pass = settings.ADMIN_USER_PASSWORD


@receiver(post_save, sender=Application)
def handle_new_application(sender, instance, created, **kwargs):
    if created:
        # This is we would call a Celery task:
        # send_application_confirmation.delay(instance.id)
        # For now, we call it directly:
        try:
            send_application_confirmation(instance)
        except Exception as e:
            print(f"Email failed: {e}")


@receiver(post_migrate)
def create_superuser(sender, **kwargs):
    User = get_user_model()
    if not User.objects.filter(username=superuser_name).exists():
        User.objects.create_superuser(superuser_name, superuser_name, superuser_pass)
