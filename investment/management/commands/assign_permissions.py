from django.core.management.base import BaseCommand
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from investment.models import Investor
from django.contrib.auth import get_user_model
User = get_user_model()

class Command(BaseCommand):
    help = 'Assign change_investor permission to all users with\
        with a Businesses model instance.'

    def handle(self, *args, **kwargs):
        content_type = ContentType.objects.get_for_model(Investor)
        change_permission = Permission.objects.get(
            codename='change_investor',
            content_type=content_type
        )
        for user in User.objects.all():
            user.user_permissions.add(change_permission)
        self.stdout.write(self.style.SUCCESS('Permissions assigned successfully.'))