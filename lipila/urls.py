from django.urls import path, include
from . import views

# Add a path for browsing the API
urlpatterns = [
    path('', views.checkout, name='checkout'),
]
