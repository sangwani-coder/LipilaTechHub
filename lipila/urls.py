from django.urls import path, include
from . import views

# Add a path for browsing the API
urlpatterns = [
    path('embedded_form', views.embedded_form, name='embedded_form'),
]
