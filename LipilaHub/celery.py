from __future__ import absolute_import
import os
from celery import Celery
from django.conf import settings

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'LipilaHub.settings')

app = Celery('lipila_rest_api')

# Using a string here means the worker doesn't 
# have to serialize the configuration object to 
# child processes. - namespace='CELERY' means all 
# celery-related configuration keys should 
# have a `CELERY_` prefix.
app.config_from_object('django.conf:settings',
                       namespace='CELERY')

# Load task modules from all registered Django app configs.
app.autodiscover_tasks()

# Create the Celery app instance
app = Celery('project_name')

# Configure Celery using settings from Django settings.py
app.config_from_object('django.conf:settings', namespace='CELERY')

# Discover and auto-register tasks from all installed apps
app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)

# Set up the periodic tasks below