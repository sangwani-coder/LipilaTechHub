from django.urls import path
from . import views, views2
from django.views.generic import TemplateView


urlpatterns = [
    path('transactions/', views2.disbursement_transactions, name='transactions'),
    # POS view
    path('pos/generate/receipt/<int:pk>/', views2.generate_receipt, name='generate_receipt'),
    path('pos/process/transact/', views2.process_pos_cash_transaction, name='process_cash_transaction'),
    path('pos/', views2.pos_view, name='pos'),
    path('products/add/', views2.add_product, name='add_product'),
    path('products/add/discount/<int:pk>/', views2.add_discount, name='add_discount'),
    path('products/list/', views2.list_products, name='list_products'),
    path('products/edit/<int:pk>/', views2.edit_product, name='edit_product'),
    path('products/delete/<int:pk>/', views2.delete_product, name='delete_product'),
    # approve and reject withdraw requests
    path('withdrawals/<int:pk>/approve/', views2.approve_withdrawal, name='approve_withdrawal'),
    path('withdrawals/<int:pk>/reject/', views2.reject_withdrawal, name='reject_withdrawal'),
    path('disbursements/', views2.disbursement_view, name='disbursement'),
    path('disbursements/mtn/', views2.mtn_disbursement_view, name='mtn_disbursement_form'),
    path('disbursements/airtel', views2.AirtelDisbursementView.as_view(), name='airtel_disbursement_form'),
    path('', views.index, name='index'),
    path('withdraw/', views.withdraw, name='withdraw'),
    path('bill/payment/momo/<int:unique_id>/', views.mobile_money_payment_view, name='mobile_money_payment'),
    path('bill/payment/paylater/<int:unique_id>/', views.pay_later_view, name='pay_later'),
    path('bill/pay/', views.bill_payment_view, name='user_bill_payment'),
    path('get_client_name/', views.get_client_name, name='get_client_name'),
    path('billing/', views.billing_view, name='billing'),
    path('login/', views.login_view, name='login'),
    path('dashboard/<str:user>/', views.consumer_dashboard_view, name='consumer_dashboard'),
    path('collections/<str:user>/', views.dashboard_view, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_consumer, name='register_consumer'),
    path('register/admin/', views.register_user, name='register'),
    path('register/business/', views.register_business, name='register_business'),
    path('success/', TemplateView.as_view(template_name="success.html"), name='success'), 
    path('failure/', TemplateView.as_view(template_name="failed.html"), name='fail'), 
    path('help/', views.help_view, name='help'),
    path('privacy-policy/', views.privacy_policy_view, name='privacy_policy'),
    path('terms/', views.terms_view, name='terms'),
    path('transaction/history/', views.transaction_history_view, name='transaction_history'),
    path('payment/', views.submit_payment_view, name='submit_bill_collection'),
    path('generate_qr_code_pdf/<str:unique_id>/', views.generate_pdf, name='generate_pdf'),
]
