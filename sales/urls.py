from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from sales import views
from lipila.views import budget


urlpatterns = [
    path('dashboard/', views.sales_dashboard_view, name='dashboard'),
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
    path('discounts/', views.discounts_view, name='discounts'),
    # Payment URLS
    path('payment/complete/', views.complete_payment_view, name='complete_payment'),
    path('payments/<int:unique_id>/',
         views.process_payment_view, name='process_payment'),
    path('payment/initiate/', views.initiate_payment_view, name='start_payment'),
    path('bill/payment/paylater/<int:unique_id>/',
         views.pay_later_view, name='pay_later'),
    path('transactions/bill/payment/',
         views.start_invoice_payment, name='invoice_payment'),
    path('withdraw/', views.request_withdraw_view, name='withdraw'),
    path('confirm/ussd/payment/', views.confirm_ussd_payment,
         name='confirm_ussd_payment'),
    # user expense tracker
    path('tools/add/expense/', budget.ExpenseCreateView.as_view(), name='add_expense'),
    path('tools/expense-tracker/<str:user>/', budget.ExpenseListView.as_view(),
         name='expense_tracker'),
    path('tools/budget-maker/<str:user>/',
         budget.budget_maker, name='budget_maker'),
    
    # Disbursement urls
    path('withdrawals/<int:pk>/approve/',
         views.approve_withdrawal, name='approve_withdrawal'),
    path('withdrawals/<int:pk>/reject/',
         views.reject_withdrawal, name='reject_withdrawal'),
    path('withdrawals/pending/', views.list_pending_withdrawals,
         name='pending_withdrawals'),
    path('disbursements/mtn/', views.mtn_disbursement_view, name='mtn_disbursement'),
    path('disbursements/airtel', views.AirtelDisbursementView.as_view(),
         name='airtel_disbursement_form'),
    path('disbursements/transaction/history/',
         views.disbursement_transactions, name='transactions'),
    # Transaction history URLS
    path('transactions/generate/invoice/<int:pk>/', views.generate_document,
         name='generate_document'),
    path('transactions/generate/receipt/<int:pk>/<str:receipt_type>/',
         views.generate_receipt, name='generate_receipt'),
    path('transactions/receipt/<int:pk>/', views.download_receipt,
         name='download_receipt'),
    path('transactions/report/<int:reference>/', views.transaction_details_view,
         name='transaction_detail'),
    path('transactions/report/download/', views.transaction_report_view,
         name='download_report'),
    path('transaction/history/', views.transaction_history_view,
         name='transaction_history'),
    # Customer bill management URLS
    path('billing/my-bills/', views.billing_view, name='billing'),
    path('generate_qr_code_pdf/<str:unique_id>/',
         views.generate_pdf, name='generate_pdf'),
    
    # Template Views urls
    path('success/', TemplateView.as_view(template_name='success.html'), name='success'),
    path('failure/', TemplateView.as_view(template_name='failed.html'), name='fail'),
    # Products
    path('products/add/', views.product_add, name='product_add'),
    path('products/edit/<int:pk>/', views.product_edit, name='product_edit'),
    path('products/list/', views.products_list, name='products_list'),
    path('products/delete/<int:pk>/', views.product_delete, name='product_delete'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
