from django.contrib import admin
from django.urls import path, include

from CommandDesk.errors import custom_500_view, custom_404_view

handler404 = custom_404_view
handler500 = custom_500_view

urlpatterns = [
    path('admin/doc/', include('django.contrib.admindocs.urls')),
    path('admin/', admin.site.urls),
    path('', include('CommandDesk.urls')),
    path('api/', include(('api.urls', 'api'), namespace='api')),
    path('lbs/', include(('lipila.urls', 'lipila'), namespace='lipila')),
    # path('smartskool/', include(('smartskool.urls', 'smartskool'), namespace='smartskool')),
    # path('lipila_sdk/', include('lipila_sdk.urls')),
    # path('ussd/', include('ussd.urls')),
]
