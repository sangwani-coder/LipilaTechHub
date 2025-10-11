from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [
     # Users
    path("users/", views.user_list, name="user_list"),
    path("users/add/", views.user_add, name="user_add"),
    path("users/<int:pk>/edit/", views.user_edit, name="user_edit"),
    path("users/<int:pk>/delete/", views.user_delete, name="user_delete"),

    # Zpay Login
    path("login/", views.zpay_login, name="zpay_login"),
    path("endshift/", views.end_shift, name="end_shift"),

    # Collection POS
    path("user-collections/", views.user_collections, name="user_collections"),
    path("collections/", views.collection_pos, name="collection_pos"),
    path('dashboard/', views.dashboard_view, name='dashboard'),    
    # Template Views urls
    path('success/', TemplateView.as_view(template_name='success.html'), name='success'),
    path('failure/', TemplateView.as_view(template_name='failed.html'), name='fail'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
