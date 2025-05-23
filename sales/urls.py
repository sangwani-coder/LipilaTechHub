from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views
from lipila.views import budget, generic
from .views import (
    initiate_payment_view, process_payment_view,
    complete_payment_view, confirm_ussd_payment,
    pay_later_view, start_invoice_payment,
    request_withdraw_view, disbursement_transactions,
    approve_withdrawal, reject_withdrawal,
    mtn_disbursement_view, AirtelDisbursementView,
    list_pending_withdrawals,
)
from .views import (product_add, product_edit, products_list, product_delete,
    product_detail
)


urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    # Customer Management URLS
    path('customer/detail/<str:id>/', views.customer_detail, name='customer_detail'),
    path('customer/edit/<int:pk>/', views.customer_edit, name='customer_edit'),
    path('customers/create/', views.customer_create, name='customer_create'),
    path('customers/list/', views.customer_list, name='customer_list'),
    # Invoice Management URLS
    path('documents/create/invoice/quote/', views.create_sales_doc, name='create_sales_doc'),
    path('documents/create/<int:bill_to_id>/', views.document_create, name='document_create'),
    path('documents/detail/<str:id>/', views.document_detail, name='document_detail'),
    path('documents/status/update/<str:id>/', views.update_doc_status, name='document_status'),
    path('documents/edit/<str:id>/', views.document_edit, name='document_edit'),
    path('documents/delete/<str:id>/', views.document_delete, name='document_delete'),
    path('documents/<str:document_type>/', views.document_list, name='document_list'),
    path('billing/details/<str:identifier>/', views.pay_invoice, name='invoice_payment'),
    # Discounts urls
    path('discounts/', generic.discounts_view, name='discounts'),
    # Payment URLS
    path('payment/complete/', complete_payment_view, name='complete_payment'),
    path('payments/<int:unique_id>/',
         process_payment_view, name='process_payment'),
    path('payment/initiate/', initiate_payment_view, name='start_payment'),
    path('bill/payment/paylater/<int:unique_id>/',
         pay_later_view, name='pay_later'),
    path('transactions/bill/payment/',
         start_invoice_payment, name='invoice_payment'),
    path('withdraw/', request_withdraw_view, name='withdraw'),
    path('confirm/ussd/payment/', confirm_ussd_payment,
         name='confirm_ussd_payment'),
    # user expense tracker
    path('tools/add/expense/', budget.ExpenseCreateView.as_view(), name='add_expense'),
    path('tools/expense-tracker/<str:user>/', budget.ExpenseListView.as_view(),
         name='expense_tracker'),
    path('tools/budget-maker/<str:user>/',
         budget.budget_maker, name='budget_maker'),
    
    # Disbursement urls
    path('withdrawals/<int:pk>/approve/',
         approve_withdrawal, name='approve_withdrawal'),
    path('withdrawals/<int:pk>/reject/',
         reject_withdrawal, name='reject_withdrawal'),
    path('withdrawals/pending/', list_pending_withdrawals,
         name='pending_withdrawals'),
    path('disbursements/mtn/', mtn_disbursement_view, name='mtn_disbursement'),
    path('disbursements/airtel', AirtelDisbursementView.as_view(),
         name='airtel_disbursement_form'),
    path('disbursements/transaction/history/',
         disbursement_transactions, name='transactions'),
    # Transaction history URLS
    path('transactions/generate/invoice/<int:pk>/', generic.generate_document,
         name='generate_document'),
    path('transactions/generate/receipt/<int:pk>/<str:receipt_type>/',
         generic.generate_receipt, name='generate_receipt'),
    path('transactions/receipt/<int:pk>/', generic.download_receipt,
         name='download_receipt'),
    path('transactions/report/<int:reference>/', generic.transaction_details_view,
         name='transaction_detail'),
    path('transactions/report/download/', generic.transaction_report_view,
         name='download_report'),
    path('transaction/history/', generic.transaction_history_view,
         name='transaction_history'),
    # Customer bill management URLS
    path('billing/my-bills/', generic.billing_view, name='billing'),
    path('billing/my-bills/', generic.billing_view, name='billing'),
    path('get_client_name/', generic.get_client_name, name='get_client_name'),
    # General authenicated user URLS
    path('dashboard/<str:user>/', generic.consumer_dashboard_view,
         name='consumer_dashboard'),
    path('generate_qr_code_pdf/<str:unique_id>/',
         generic.generate_pdf, name='generate_pdf'),
    
    # Template Views urls
    path('success/', TemplateView.as_view(template_name='success.html'), name='success'),
    path('failure/', TemplateView.as_view(template_name='failed.html'), name='fail'),
    # Products
    path('products/add/', product_add, name='product_add'),
    path('products/edit/<int:pk>/', product_edit, name='product_edit'),
    path('products/list/', products_list, name='products_list'),
    path('products/delete/<int:pk>/', product_delete, name='product_delete'),
    path('products/<int:pk>/', product_detail, name='product_detail'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
