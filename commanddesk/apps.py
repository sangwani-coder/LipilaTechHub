from django.apps import AppConfig


class CommanddeskConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'commanddesk'

    def ready(self):
        import commanddesk.signals
