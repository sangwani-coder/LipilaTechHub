from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [    
    path('', views.index, name='index'),
    # Dashboards
    path('dashboard/<str:user>/', views.dashboard,
         name='dashboard'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
