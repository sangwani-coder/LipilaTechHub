from django.urls import path
from . import views
from django.urls import path
from .views import (
    cost_estimates_view, platform_costs_view,
    accounts_reports_view,
    hr_employees_view, hr_payroll_view, 
    hr_leave_view, hr_recruitment_view, hr_performance_view,
)

urlpatterns = [
    path('', views.index, name='index'),
    # dashboard
    path('lbs/dashboard/admin/', views.admin_dashboard_view, name='admin_dashboard'),
    # Customer Management URLS
    path('lbs/customer/detail/<str:id>/', views.customer_detail, name='customer_detail'),
    path('lbs/customer/edit/<int:id>/', views.customer_edit, name='customer_edit'),
    path('lbs/customers/create/', views.customers_create, name='customers_create'),
    path('lbs/customers/list/', views.customers_list, name='customers_list'),
    # Invoice Management URLS
    path('lbs/invoice/detail/<str:id>/', views.invoice_detail, name='invoice_detail'),
    path('lbs/invoice/edit/<str:id>/', views.invoice_edit, name='invoice_edit'),
    path('lbs/sales/lists/<str:invoice_type>/', views.invoice_list_view, name='invoice_list'),
    path('lbs/invoice/create/bill-to/<int:bill_to_id>/', views.invoice_bill_to, name='invoice_bill_to'),
    path('lbs/billing/details/<str:identifier>/', views.pay_invoice, name='invoice_payment'),
    # Quotation Management URLS
    path('lbs/quotation/create/', views.quotation_create, name='quotation_create'),
    # Bill Management URLS
    path('lbs/create_bill/', views.create_bill_view, name='bill_create'),
    path('lbs/bills/', views.bill_list_view, name='bill_list'),
    path('lbs/bills/<str:reference>/', views.bill_detail_view, name='bill_detail'),
    # Information Page URLS
    path('lbs/contact-us/', views.contact_us_view, name='contact_us'),
    path('lbs/about/us/', views.about, name='about'),
    
    # Costs URLs
    path('lbs/costs/estimates/', cost_estimates_view, name='cost_estimates'),
    path('lbs/costs/platform/', platform_costs_view, name='platform_costs'),

    # Accounts URLs
    path('lbs/accounts/reports/', accounts_reports_view, name='accounts_reports'),
    
    # HR URLs
    path('lbs/hr/employees/', hr_employees_view, name='hr_employees'),
    path('lbs/hr/payroll/', hr_payroll_view, name='hr_payroll'),
    path('lbs/hr/leave/', hr_leave_view, name='hr_leave'),
    path('lbs/hr/recruitment/', hr_recruitment_view, name='hr_recruitment'),
    path('lbs/hr/performance/', hr_performance_view, name='hr_performance'),
]