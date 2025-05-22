from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from .views import budget, generic
from .views.payment import (
    initiate_payment_view, process_payment_view,
    complete_payment_view, confirm_ussd_payment,
    pay_later_view, start_invoice_payment,
    request_withdraw_view, disbursement_transactions,
    approve_withdrawal, reject_withdrawal,
    mtn_disbursement_view, AirtelDisbursementView,
    list_pending_withdrawals,
)
from .views.auth import (
    login_view, logout_view, register_account_admin,
    register_consumer, register_business,
    activate_business,
)

from .views.profile import (
    profile_preview, business_profile_preview,
    profile_edit, business_profile_edit)


from .views.erp import (
    hr_employees_view,  hr_employee_add_view,
    hr_recruitment_view, hr_performance_view, hr_dashboard_view,
    sm_dashboard_view, hr_create_department, hr_delete_department, hr_departments_view,
    hr_edit_department, hr_create_department_from_modal, hr_employee_detail,
    hr_employee_edit_view, product_add, product_edit, products_list, product_delete,
    product_detail
)

from .views.payroll import (
    PayrollPeriodDetailView, PayrollPeriodSummaryView,
    add_payroll_record, create_payroll_period, hr_payslip_view,close_payroll_period,
    edit_payroll_period,)

urlpatterns = [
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
    # profile management url
    path('profile/preview/', profile_preview, name='profile'),
    path('profile/business/preview/<str:unique_id>/', business_profile_preview,
         name='business_profile_preview'),
    path('profile/edit/', profile_edit, name='profile_edit'),
    path('profile/business/edit/', business_profile_edit,
         name='business_profile_edit'),
    path('', generic.index, name='index'),
    # Information URLS - services, terms and privacy
    path('info/services/', generic.about_services_view, name='about_services'),
    path('info/help/', generic.help_view, name='help'),
    path('info/privacy-policy/', generic.privacy_policy_view, name='privacy_policy'),
    path('info/cookie-policy/', generic.cookie_policy_view, name='cookie_policy'),
    path('info/terms/', generic.terms_view, name='terms'),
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
    path('dashboard/', generic.dashboard_view, name='dashboard'),
    path('sales/dashboard/', generic.sales_dashboard_view, name='sales_dashboard'),
    path('generate_qr_code_pdf/<str:unique_id>/',
         generic.generate_pdf, name='generate_pdf'),
    # Account management URLS
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register_consumer, name='register_consumer'),
    path('register/admin/', register_account_admin,
         name='register_account_admin'),
    path('register/business/', register_business, name='register_business'),
    path('activate/<uidb64>/<token>/',
         activate_business, name='activate_business'),
    # Template Views urls
    path('success/', TemplateView.as_view(template_name='success.html'), name='success'),
    path('failure/', TemplateView.as_view(template_name='failed.html'), name='fail'),

    # Employee management URLS
    path('hr/dashboard/', hr_dashboard_view, name='hr_dashboard'),
    path('hr/employees/', hr_employees_view, name='hr_employees'),
    path('hr/employee/<int:pk>/manage/',
         hr_employee_detail, name='hr_employee_detail'),
    path('hr/employee/add', hr_employee_add_view, name='hr_employee_add'),
    path('hr/employee/<int:pk>/edit/',
         hr_employee_edit_view, name='hr_employee_edit'),
    # Payroll record management
    path('hr/payroll/periods/<int:pk>/detail/', PayrollPeriodDetailView.as_view(),
         name='payroll_period_detail'),
    path('hr/payroll/periods/summary/', PayrollPeriodSummaryView.as_view(),
         name='payroll_period_summary'),
    path('hr/payroll/<int:pk>/edit/', add_payroll_record, name='add_payroll_record'),
    path('hr/payroll-period/<int:pk>/edit/', edit_payroll_period, name='edit_payroll_period'),
    path('hr/payroll/<int:pk>/close/', close_payroll_period, name='close_payroll_period'),
    path('hr/payroll/create', create_payroll_period,
         name='hr_payroll_create'),
    path('hr/payslip/', hr_payslip_view, name='hr_payslip'),

    path('hr/recruitment/', hr_recruitment_view, name='hr_recruitment'),
    path('hr/performance/', hr_performance_view, name='hr_performance'),
    # Department management
    path('hr/departments/add/', hr_create_department, name='hr_department_add'),
    path('hr/departments/add/modal/', hr_create_department_from_modal,
         name='hr_department_add_modal'),
    path('hr/departments/<int:pk>/delete/', hr_delete_department,
         name='hr_department_delete'),
    path('hr/departments/', hr_departments_view, name='hr_departments'),
    path('hr/departments/<int:pk>/edit/', hr_edit_department,
         name='hr_department_edit'),
    # Products
    path('products/add/', product_add, name='product_add'),
    path('products/edit/<int:pk>/', product_edit, name='product_edit'),
    path('products/list/', products_list, name='products_list'),
    path('products/delete/<int:pk>/', product_delete, name='product_delete'),
    path('products/<int:pk>/', product_detail, name='product_detail'),
    # SM
    path('sm/dashboard/', sm_dashboard_view, name='sm_dashboard'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
