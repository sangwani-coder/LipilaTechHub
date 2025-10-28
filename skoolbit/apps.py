from django.apps import AppConfig


class SchoolManagerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'skoolbit'

    def ready(self):
        import skoolbit.signals  # ✅ Ensure this runs on startup
