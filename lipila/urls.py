from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views

from .view.auth import (
    login_view, logout_view, register_account_admin,
    register_consumer, register_business,
    activate_business,
)

from .view.profile import (
    profile_preview, business_profile_preview,
    profile_edit, business_profile_edit)

urlpatterns = [
    # Dashboards
    path('dashboard/<str:user>/', views.consumer_dashboard_view,
         name='consumer_dashboard'),
    path('dashboard/', views.main_dashboard_view, name='dashboard'),
    # profile management url
    path('profile/preview/', profile_preview, name='profile'),
    path('profile/business/preview/<str:unique_id>/', business_profile_preview,
         name='business_profile_preview'),
    path('profile/edit/', profile_edit, name='profile_edit'),
    path('profile/business/edit/', business_profile_edit,
         name='business_profile_edit'),
    path('', views.index, name='index'),
    # Information URLS - services, terms and privacy
    path('info/services/', views.about_services_view, name='about_services'),
    path('info/help/', views.help_view, name='help'),
    path('info/privacy-policy/', views.privacy_policy_view, name='privacy_policy'),
    path('info/cookie-policy/', views.cookie_policy_view, name='cookie_policy'),
    path('info/terms/', views.terms_view, name='terms'),
    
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
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
