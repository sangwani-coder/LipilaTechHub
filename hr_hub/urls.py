from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views

from .payroll import (
    PayrollPeriodDetailView, PayrollPeriodSummaryView,
    add_payroll_record, create_payroll_period, hr_payslip_view, close_payroll_period,
    edit_payroll_period,)

urlpatterns = [    
    # Employee management URLS
    path('dashboard/', views.hr_dashboard_view, name='hr_dashboard'),
    path('employees/', views.hr_employees_view, name='hr_employees'),
    path('employee/<int:pk>/manage/',
         views.hr_employee_detail, name='hr_employee_detail'),
    path('employee/add', views.hr_employee_add_view, name='hr_employee_add'),
    path('employee/<int:pk>/edit/',
         views.hr_employee_edit_view, name='hr_employee_edit'),
    # Payroll record management
    path('payroll/periods/<int:pk>/detail/', PayrollPeriodDetailView.as_view(),
         name='payroll_period_detail'),
    path('payroll/periods/summary/', PayrollPeriodSummaryView.as_view(),
         name='payroll_period_summary'),
    path('payroll/<int:pk>/edit/', add_payroll_record, name='add_payroll_record'),
    path('payroll-period/<int:pk>/edit/', edit_payroll_period, name='edit_payroll_period'),
    path('payroll/<int:pk>/close/', close_payroll_period, name='close_payroll_period'),
    path('payroll/create', create_payroll_period,
         name='hr_payroll_create'),
    path('payslip/', hr_payslip_view, name='hr_payslip'),

    path('recruitment/', views.hr_recruitment_view, name='hr_recruitment'),
    path('performance/', views.hr_performance_view, name='hr_performance'),
    # Department management
    path('departments/add/', views.hr_create_department, name='hr_department_add'),
    path('departments/add/modal/', views.hr_create_department_from_modal,
         name='hr_department_add_modal'),
    path('departments/<int:pk>/delete/', views.hr_delete_department,
         name='hr_department_delete'),
    path('departments/', views.hr_departments_view, name='hr_departments'),
    path('departments/<int:pk>/edit/', views.hr_edit_department,
         name='hr_department_edit'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
