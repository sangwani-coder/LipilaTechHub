from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [    
    path('', views.index, name='index'),
    path('dashboard/', views.admin_dashboard, name='sm_dashboard'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
