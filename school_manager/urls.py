from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [
    path('school/<int:pk>/edit/', views.school_profile_update, name="school_profile_update"),
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
