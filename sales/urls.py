from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from sales import views


urlpatterns = [
    # invoice payment
    path('', views.index, name='index'),
    path('invoice/payment/<int:identifier>/',
         views.invoice_payment, name='invoice_payment'),
    path('dashboard/', views.sales_dashboard_view, name='dashboard'),
    # Customer Management URLS
    path('customer/detail/<str:id>/',
         views.customer_detail, name='customer_detail'),
    path('customer/edit/<int:pk>/', views.customer_edit, name='customer_edit'),
    path('customers/create/', views.customer_create, name='customer_create'),
    path('customers/list/', views.customer_list, name='customer_list'),
    # Invoice Management URLS
    path('documents/create/', views.create_sales_doc, name='create_sales_doc'),
    path('documents/create/<int:bill_to_id>/',
         views.document_create, name='document_create'),
    path('documents/detail/<str:id>/',
         views.document_detail, name='document_detail'),
    path('documents/status/update/<str:id>/',
         views.update_doc_status, name='document_status'),
    path('documents/edit/<str:id>/', views.document_edit, name='document_edit'),
    path('documents/delete/<str:id>/',
         views.document_delete, name='document_delete'),
    path('documents/<str:document_type>/',
         views.document_list, name='document_list'),
    path('billing/details/<str:identifier>/',
         views.share_document, name='share_document'),
    path('documents/download/receipt/<int:pk>/',
         views.generate_receipt, name='generate_receipt'),
    path('report/generation/', views.document_reports, name='document_reports'),
    path('documents/convert/quote/<int:id>/',
         views.convert_quote_to_invoice, name='convert_quote_to_invoice'),
    # Discounts urls
    path('discounts/', views.discounts_view, name='discounts'),
    path('transactions/bill/payment/',
         views.start_invoice_payment, name='bills_payment'),
    # Transaction history URLS
    path('transactions/generate/invoice/<int:pk>/', views.generate_document,
         name='generate_document'),
    path('transactions/receipt/<int:pk>/', views.download_receipt,
         name='download_receipt'),
    # Customer bill management URLS
    path('billing/my-bills/', views.billing_view, name='billing'),
    path('generate_qr_code_pdf/<str:unique_id>/',
         views.generate_pdf, name='generate_pdf'),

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
