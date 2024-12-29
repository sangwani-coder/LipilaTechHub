from django.urls import path
from .views import submit_bill_collection

urlpatterns = [
    path('submit_bill_collection/', submit_bill_collection, name='submit_bill_collection'),
]