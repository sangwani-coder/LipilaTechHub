from django.urls import path, include
from . import views

# Add a path for browsing the API
urlpatterns = [
    path('payment/send/', views.standalone_form, name='make_payment'),
    path('embedded_form/', views.embedded_form, name='embedded_form'),
    path('payment/', views.submit_payment_form, name='submit_payment_form'),
    path('payment/success', views.success, name='success'),
    path('payment/failed', views.failure, name='failure'),
]
