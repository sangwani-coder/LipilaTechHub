from django.urls import path
from . import views

urlpatterns = [
    path("customer/detail/<str:id>/", views.customer_detail, name="customer_detail"),
    path("customers/create/", views.customers_create, name="customers_create"),
    path("customers/list/", views.customers_list, name="customers_list"),
    path("invoice/detail/<str:id>/", views.invoice_detail, name="invoice_detail"),
    path("invoice/edit/<str:id>/", views.invoice_edit, name="invoice_edit"),
    path("invoices/list/", views.invoice_list_view, name="invoice_list"),
    path("invoice/create/<int:bill_to_id>/", views.invoice_create, name="invoice_create"),
    path('invoice/payment/<str:identifier>/', views.pay_invoice, name='invoice_payment'),
    path("create_bill/", views.create_bill_view, name="bill_create"),
    path("bills/", views.bill_list_view, name="bill_list"),
    path("bills/<str:reference>/", views.bill_detail_view, name="bill_detail"),
    path("", views.index, name="index"),
    path("contact-us/", views.contact_us_view, name="contact_us"),
    path("about/us/", views.about, name="about"),
    path("about/lipila/", views.lipila, name="lipila"),
    path("about/luso/", views.luso, name="luso"),
    path("about/smartskool/", views.smartskool, name="smartskool"),
    path("about/business/", views.business, name="business"),
]