from django.urls import path
from . import views


urlpatterns = [
    path('', views.index, name='index'),
    path('contact-us/', views.contact_us_view, name='contact_us'),
    path('about/us/', views.about, name='about'),
    path('about/lipila/', views.lipila, name='lipila'),
    path('about/luso/', views.luso, name='luso'),
    path('about/smartskool/', views.smartskool, name='smartskool'),
    path('about/business/', views.business, name='business'),
]
