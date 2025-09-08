from django.conf import settings
from django.urls import path
from django.conf.urls.static import static
from . import views


handler400 = 'commanddesk.views.handle_value_error'

urlpatterns = [
    path('', views.index, name='index'),
    path('lbs/management-console/', views.console, name='console'),
    # dashboard
    path('lbs/dashboard/admin/', views.staff_dashboard_view, name='admin_dashboard'),
    
    # Information Page URLS
    path('lbs/contact-us/', views.contact_us_view, name='contact_us'),
    path('lbs/features/', views.features, name='features'),
    path('lbs/terms/pricing/', views.pricing, name='pricing'),
    path('lbs/get-started/', views.get_started, name='get_started'),
    # Costs URLs
    path('lbs/costs/estimates/', views.cost_estimates_view, name='cost_estimates'),
    path('lbs/costs/platform/', views.platform_costs_view, name='platform_costs'),

    # Accounts URLs
    # path('lbs/accounts/reports/', views.accounts_reports_view, name='accounts_reports'),
    path('submit-testimonial/', views.submit_testimonial, name='submit_testimonial'),
    path('testimonials/', views.view_testimonials, name='view_testimonials'),
    # Promos
    path('lbs/promos/', views.lipila_promos, name='promos'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)