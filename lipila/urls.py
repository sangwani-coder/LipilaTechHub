from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from .views import budgetflow_views, inventorymanager_views, views
from .views.payment_views import (
    initiate_payment_view, 
    process_payment_view, 
    complete_payment_view, 
    pay_later_view,
    start_invoice_payment,
    request_withdraw_view,
    )
from .views.account_views import(
    login_view, logout_view, 
    register_user, register_consumer, register_business
)

from .views.profile_views import (
    profile_preview, business_profile_preview,
    profile_edit, business_profile_edit)

from .views.disbursement_views import (
    disbursement_transactions,
    approve_withdrawal, reject_withdrawal,
    mtn_disbursement_view, AirtelDisbursementView,
    list_pending_withdrawals,
    )

urlpatterns = [
    # Discounts urls
    path('discounts/', views.discounts_view, name='discounts'),
    # Payment URLS
    path('payment/complete/', complete_payment_view, name='complete_payment'),
    path('bill/payment/momo/<int:unique_id>/', process_payment_view, name='process_payment'),
    path('payment/initiate/', initiate_payment_view, name='start_payment'),
    path('bill/payment/paylater/<int:unique_id>/', pay_later_view, name='pay_later'),
    path('transactions/bill/payment/', start_invoice_payment, name='invoice_payment'),
    path('withdraw/', request_withdraw_view, name='withdraw'),
    # user expense tracker
    path('tools/add/expense/', budgetflow_views.ExpenseCreateView.as_view(), name='add_expense'),  #
    path('tools/expense-tracker/<str:user>/', budgetflow_views.ExpenseListView.as_view(), name='expense_tracker'),
    path('tools/budget-maker/<str:user>/', budgetflow_views.budget_maker, name='budget_maker'),
    # profile management url
    path('profile/preview/', profile_preview, name='profile'),
    path('profile/business/preview/<str:unique_id>/', business_profile_preview, name='business_profile_preview'),
    path('profile/edit/', profile_edit, name='profile_edit'),
    path('profile/business/edit/', business_profile_edit, name='business_profile_edit'),
    path('', views.index, name='index'),
    # Info URLS - paylater, paynow, cloud bill collection, etc
    path('info/about/repayment/', views.about_debt_repayment_view, name='about_debt_repayment'),
    path('info/about/paynow/', views.about_paynow_view, name='about_paynow'),
    path('info/about/cloudbilling/', views.about_cloudbillcollection_view, name='about_cloudbilling'),
    path('info/about/paylater/', views.about_paylater_view, name='about_paylater'),
    path('info/help/', views.help_view, name='help'),
    path('info/privacy-policy/', views.privacy_policy_view, name='privacy_policy'),
    path('info/terms/', views.terms_view, name='terms'),
    # Disbursement urls
    path('withdrawals/<int:pk>/approve/', approve_withdrawal, name='approve_withdrawal'),
    path('withdrawals/<int:pk>/reject/', reject_withdrawal, name='reject_withdrawal'),
    path('withdrawals/pending/', list_pending_withdrawals, name='pending_withdrawals'),
    path('disbursements/mtn/', mtn_disbursement_view, name='mtn_disbursement'),
    path('disbursements/airtel', AirtelDisbursementView.as_view(), name='airtel_disbursement_form'),
    path('disbursements/transaction/history/', disbursement_transactions, name='transactions'),
    # Transaction history URLS
    path('transactions/generate/invoice/<int:pk>/', views.generate_invoice_pdf, name='generate_invoice'),
    path('transactions/generate/receipt/<int:pk>/<str:receipt_type>/', views.generate_receipt, name='generate_receipt'),
    path('transactions/receipt/<int:pk>/', views.download_receipt, name='download_receipt'),
    path('transactions/report/<int:reference>/', views.transaction_details_view, name='transaction_detail'),
    path('transactions/report/download/', views.transaction_report_view, name='download_report'),
    path('transaction/history/', views.transaction_history_view, name='transaction_history'),
    # POS management URLS
    path('pos/process/transact/', inventorymanager_views.process_pos_cash_transaction, name='process_cash_transaction'),
    path('pos/', inventorymanager_views.pos_view, name='pos'),
    path('products/add/', inventorymanager_views.add_product, name='add_product'),
    path('products/add/discount/<int:pk>/', inventorymanager_views.add_discount, name='add_discount'),
    path('products/list/', inventorymanager_views.list_products, name='list_products'),
    path('products/edit/<int:pk>/', inventorymanager_views.edit_product, name='edit_product'),
    path('products/delete/<int:pk>/', inventorymanager_views.delete_product, name='delete_product'),
    # Customer bill management URLS
    path('bill/invoice/list/', views.list_user_invoices, name='list_user_invoices'),
    path('billing/', views.billing_view, name='billing'),
    path('get_client_name/', views.get_client_name, name='get_client_name'),
    # General authenicated user URLS
    path('dashboard/<str:user>/', views.consumer_dashboard_view, name='consumer_dashboard'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('generate_qr_code_pdf/<str:unique_id>/', views.generate_pdf, name='generate_pdf'),
    # Account management URLS
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register_consumer, name='register_consumer'),
    path('register/admin/', register_user, name='register'),
    path('register/business/', register_business, name='register_business'),
    # Template Views urls
    path('success/', TemplateView.as_view(template_name="success.html"), name='success'), 
    path('failure/', TemplateView.as_view(template_name="failed.html"), name='fail'), 
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)