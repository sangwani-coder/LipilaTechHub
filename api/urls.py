from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()

router.register(r'v1/transactions/mtn', views.MtnCollectionRequestViewSet, basename='mtn-transactions')
router.register(r'v1/transactions/airtel', views.AirtelCollectionRequestViewSet, basename='airtel-transactions')

# Add a path for browsing the API
urlpatterns = [
    path('v1/status/', views.StatusCheckView.as_view(), name='api-status'),
    path('v1/login/', views.APIRegularUserLoginView.as_view(), name='api-login'),
    path('mtn_callback/', views.mtn_callback, name='mtn_callback'),
    path('check_payment_status/<str:reference_id>/<str:transaction_type>/', views.check_payment_status, name='check_payment_status'),
    path('v1/transaction/history', views.TransationHistoryView.as_view(), name='history'),

    # Include the router's registered URLs
    path('', include(router.urls)),
    
    # include DRF's default browser view for API endpoints
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
]
