from django.conf import settings
from django.urls import path
from django.conf.urls.static import static  
from lipila.views.auth import (
    change_password,
    CustomPasswordResetView,
    CustomPasswordResetDoneView,
    CustomPasswordResetConfirmView,
    CustomPasswordResetCompleteView
)
from . import views
from .views import (
    cost_estimates_view, platform_costs_view, submit_testimonial, view_testimonials, 
    lipila_promos,
)

handler400 = 'commanddesk.views.handle_value_error'

urlpatterns = [
    path('', views.index, name='index'),
    # dashboard
    path('lbs/dashboard/admin/', views.admin_dashboard_view, name='admin_dashboard'),
    # Customer Management URLS
    path('lbs/customer/detail/<str:id>/', views.customer_detail, name='customer_detail'),
    path('lbs/customer/edit/<int:pk>/', views.customer_edit, name='customer_edit'),
    path('lbs/customers/create/', views.customer_create, name='customer_create'),
    path('lbs/customers/list/', views.customer_list, name='customer_list'),
    # Invoice Management URLS
    path('lbs/documents/create/invoice/quote/', views.create_sales_doc, name='create_sales_doc'),
    path('lbs/documents/create/<int:bill_to_id>/', views.document_create, name='document_create'),
    path('lbs/documents/detail/<str:id>/', views.document_detail, name='document_detail'),
    path('lbs/documents/status/update/<str:id>/', views.update_doc_status, name='document_status'),
    path('lbs/documents/edit/<str:id>/', views.document_edit, name='document_edit'),
    path('lbs/documents/delete/<str:id>/', views.document_delete, name='document_delete'),
    path('lbs/documents/<str:document_type>/', views.document_list, name='document_list'),
    path('lbs/billing/details/<str:identifier>/', views.pay_invoice, name='invoice_payment'),
    # Information Page URLS
    path('lbs/contact-us/', views.contact_us_view, name='contact_us'),
    path('lbs/about/us/', views.about, name='about'),
    
    # Costs URLs
    path('lbs/costs/estimates/', cost_estimates_view, name='cost_estimates'),
    path('lbs/costs/platform/', platform_costs_view, name='platform_costs'),

    # Accounts URLs
    # path('lbs/accounts/reports/', accounts_reports_view, name='accounts_reports'),
    path('submit-testimonial/', submit_testimonial, name='submit_testimonial'),
    path('testimonials/', view_testimonials, name='view_testimonials'),
    # Promos
    path('lbs/promos/', lipila_promos, name='promos'),

    # Accounts
    path('change-password/', change_password, name='change_password'),
    path('forgot-password/', CustomPasswordResetView.as_view(), name='password_reset'),
    path('forgot-password/done/', CustomPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', CustomPasswordResetCompleteView.as_view(), name='password_reset_complete'),

]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)