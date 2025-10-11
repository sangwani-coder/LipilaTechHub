from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
# Add routes here

# Add a path for browsing the API
urlpatterns = [
    # Include the router's registered URLs
    path('', include(router.urls)),
    
    # include DRF's default browser view for API endpoints
    # path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
]
