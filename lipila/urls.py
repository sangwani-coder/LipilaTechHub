from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('bill/collect/', views.bill_collection_view, name='bill_collection'),
    path('bill/pay/', views.bill_payment_view, name='bill_payment'),
    path('get_client_name/', views.get_client_name, name='get_client_name'),
    path('billing/<str:user>/', views.billing_view, name='billing'),
    path('login/', views.login_view, name='login'),
    path('dashboard/<str:user>/', views.dashboard_view, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('help/', views.help_view, name='help'),
    path('privacy-policy/', views.privacy_policy_view, name='privacy_policy'),
    path('terms/', views.terms_view, name='terms'),
    path('transaction/history/', views.transaction_history_view, name='transaction_history'),
    path('payment/', views.submit_bill_collection_view, name='submit_bill_collection'),
]
