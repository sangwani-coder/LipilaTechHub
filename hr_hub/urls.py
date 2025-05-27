from django.urls import path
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
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('employees/', views.employees_view, name='employee_list'),
    path('employee/<int:pk>/manage/',
         views.employee_detail, name='employee_detail'),
    path('employee/add', views.employee_add_view, name='employee_add'),
    path('employee/<int:pk>/edit/',
         views.employee_edit_view, name='employee_edit'),
    # Payroll record management
    path('payroll/periods/<int:pk>/detail/', PayrollPeriodDetailView.as_view(),
         name='payroll_period_detail'),
    path('payroll/periods/summary/', PayrollPeriodSummaryView.as_view(),
         name='payroll_period_summary'),
    path('payroll/<int:pk>/edit/', add_payroll_record, name='add_payroll_record'),
    path('payroll-period/<int:pk>/edit/', edit_payroll_period, name='edit_payroll_period'),
    path('payroll/<int:pk>/close/', close_payroll_period, name='close_payroll_period'),
    path('payroll/create', create_payroll_period,
         name='payroll_create'),
    path('payslip/', hr_payslip_view, name='payslip'),

    path('recruitment/', views.recruitment_view, name='recruitment'),
    path('performance/', views.performance_reviews, name='performance_reviews'),
    # Department management
    path('departments/add/', views.create_department, name='department_add'),
    path('departments/add/modal/', views.create_department_from_modal,
         name='department_add_modal'),
    path('departments/<int:pk>/delete/', views.delete_department,
         name='department_delete'),
    path('departments/', views.departments_view, name='departments'),
    path('departments/<int:pk>/edit/', views.edit_department,
         name='department_edit'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
