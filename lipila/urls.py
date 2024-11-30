from django.urls import path, include
from . import views

urlpatterns = [
    path('payment/send/', views.standalone_form, name='standalone_form'),
    path('embedded_form/', views.embedded_form, name='embedded_form'),
    path('payment/', views.submit_payment_form, name='submit_payment_form'),
]
