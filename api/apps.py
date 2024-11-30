from django.apps import AppConfig


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'

    # def ready(self):
    #     from .more_utils import initialize_mtn_sandbox_and_tokens
    #     initialize_mtn_sandbox_and_tokens()

    
