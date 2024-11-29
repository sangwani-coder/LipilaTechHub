from django.urls import path


from .views import (
    ParentDashboardView,
    PaymentHistoryView,
    StudentProgressView,
    MakePaymentView,
    ProfileView,
    CommunicationView,
)

urlpatterns = [
    path("parent-dashboard/", ParentDashboardView.as_view(), name="parent-dashboard"),
    path("payment-history/", PaymentHistoryView.as_view(), name="payment-history"),
    path("student-progress/<int:student_id>/", StudentProgressView.as_view(), name="student-progress"),
    path("make-payment/", MakePaymentView.as_view(), name="make-payment"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("communications/", CommunicationView.as_view(), name="communications"),
]
