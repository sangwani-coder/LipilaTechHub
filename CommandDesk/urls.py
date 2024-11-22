from django.urls import path
from . import views


urlpatterns = [
    path('', views.index, name='index'),
    path('about/us', views.about, name='about'),
    path('about/luso', views.luso, name='luso'),
    path('about/smartskool', views.smartskool, name='smartskool'),
    path('about/business', views.smartskool, name='business'),
]
