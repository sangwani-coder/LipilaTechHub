from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views


urlpatterns = [
    path('load-cities/', views.load_cities, name='load_cities'),
    # profile management url
    path('profile/preview/', views.profile_preview, name='profile'),
    path('profile/business/preview/<str:unique_id>/', views.business_profile_preview,
         name='business_profile_preview'),
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('profile/business/edit/', views.business_profile_edit,
         name='business_profile_edit'),
    # Account creation and login management URLS
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_consumer, name='register_consumer'),
    path('register/admin/', views.register_account_admin,
         name='register_account_admin'),
    path('register/business/', views.register_business, name='register_business'),
    path('activate/<uidb64>/<token>/', views.activate_business, name='activate_business'),
    # Accounts reset management
    path('change-password/', views.change_password, name='change_password'),
    path('forgot-password/', views.CustomPasswordResetView.as_view(), name='password_reset'),
    path('forgot-password/done/', views.CustomPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', views.CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', views.CustomPasswordResetCompleteView.as_view(), name='password_reset_complete'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
