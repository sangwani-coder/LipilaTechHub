from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),    
    # Collection POS
    path("collections/", views.collection_pos, name="collection_pos"),
    # Template Views urls
    path('success/', TemplateView.as_view(template_name='success.html'), name='success'),
    path('failure/', TemplateView.as_view(template_name='failed.html'), name='fail'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
