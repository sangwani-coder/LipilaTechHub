from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    EmployeeViewSet,
    CustomerViewSet,
    ApplicationViewSet,
    MessageViewSet,
    get_current_user,
    JobPositionViewSet,
    AssistantAPIView,
    )

router = DefaultRouter()
router.register(r'employees', EmployeeViewSet)
router.register(r'customers', CustomerViewSet)
router.register(r'applications', ApplicationViewSet)
router.register(r'messages', MessageViewSet)
router.register(r'jobs', JobPositionViewSet, basename='job')

urlpatterns = [
    path('', include(router.urls)),
    path('me/', get_current_user),
    path("assistant/ask/", AssistantAPIView.as_view(), name="assistant-ask"),
]