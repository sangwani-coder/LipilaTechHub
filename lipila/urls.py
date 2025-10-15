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
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
