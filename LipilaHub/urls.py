from django.shortcuts import redirect
from django.contrib import admin
from django.urls import path, include
from django.contrib.flatpages import views
from commanddesk.errors import custom_500_view, custom_404_view

handler404 = custom_404_view
handler500 = custom_500_view

urlpatterns = [
    path('admin/doc/', include('django.contrib.admindocs.urls')),
    path('admin/', admin.site.urls),
    path('', include('commanddesk.urls')),
    path('api/', include(('api.urls', 'api'), namespace='api')),
    path('zpay/', include(('lipila.urls', 'lipila'), namespace='lbs')),
    path('help/', views.flatpage, {'url': '/help/'}, name='help'),
    path('accounts/', include(('accounts_manager.urls', 'accounts_manager'), namespace='accounts')),
    # LBS Apps
    path('investment/', include(('investment.urls', 'investment'), namespace='investment')),
    path('quickquote/', include(('sales.urls', 'sales'), namespace='quickquote')),
    path('hr-hub/', include(('hr_hub.urls', 'hr_hub'), namespace='hr')),
    path('school-manager/', include(('school_manager.urls', 'school_manager'), namespace='school')),
    path('patron/', include(('patron.urls', 'patron'), namespace='patron')),
    path('kwacha/', include(('kwacha.urls', 'kwacha'), namespace='kwacha')),
    path('favicon.ico', lambda request: redirect('static/images/favicon.ico', permanent=True)),
]
