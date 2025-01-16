from django.apps import AppConfig


class LipilaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'lipila'

    def ready(self):
        import lipila.signals
