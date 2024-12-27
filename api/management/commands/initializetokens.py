from django.core.management.base import BaseCommand
from api.more_utils import initialize_mtn_sandbox_and_tokens
from django.conf import settings

cache = settings.REDIS_CACHE

class Command(BaseCommand):
    help = 'Initialize MTN sandbox and tokens'
    
    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.NOTICE(
                    'Token Initializing started....'))
        try:
            msg = initialize_mtn_sandbox_and_tokens()
            self.stdout.write(self.style.SUCCESS(msg))
            
        except Exception as e:
            self.stderr.write(self.style.ERROR(
                f'Error initializing MTN sandbox and tokens: {e}'))
