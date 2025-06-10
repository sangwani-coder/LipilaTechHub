from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [
    path('', views.index, name='index'),
    # Dashboards
    path('dashboard/<str:user>/', views.consumer_dashboard_view,
         name='consumer_dashboard'),
    path('dashboard/', views.main_dashboard_view, name='dashboard'),
    # Information URLS - services, terms and privacy
    path('info/services/', views.about_services_view, name='about_services'),
    path('info/help/', views.help_view, name='help'),
    path('info/privacy-policy/', views.privacy_policy_view, name='privacy_policy'),
    path('info/cookie-policy/', views.cookie_policy_view, name='cookie_policy'),
    path('info/terms/', views.terms_view, name='terms'),
    
    # Template Views urls
    path('success/', TemplateView.as_view(template_name='success.html'), name='success'),
    path('failure/', TemplateView.as_view(template_name='failed.html'), name='fail'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
