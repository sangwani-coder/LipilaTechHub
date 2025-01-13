from django.urls import path
from ussd import views

urlpatterns = [
    path('ussd_callback/', views.ussd_callback, name='ussd_callback'),
]
