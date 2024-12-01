from django.urls import path

from . import views

urlpatterns = [
    # API status
    path('api/status/', views.StatusCheckView.as_view(), name='api-status'),
    # Authentication
    path('signup/', views.SignupView.as_view(), name='signup'),
    path('login/', views.LoginView.as_view(), name='login'),
    # School api endpoints
    path("assign-user-to-school/", views.AssignUserToSchoolView.as_view(), name="assign-user-to-school"),
    path("admin-dashboard/", views.AdminDashboardView.as_view(), name="admin-dashboard"),
    path("payment-management/", views.PaymentManagementView.as_view(), name="payment-management"),
    path("add-student/", views.AddStudentView.as_view(), name="add-student"),
    path("manage-students/", views.ManageStudentsView.as_view(), name="manage-students"),
    path("manage-students/<int:student_id>/", views.ManageStudentsView.as_view(), name="delete-student"),
    path("teacher-management/", views.TeacherManagementView.as_view(), name="teacher-management"),
    path("class-management/<int:school_id>", views.ClassManagementView.as_view(), name="class-management"),
    path("class-management/<int:school_id>/create/", views.ClassManagementView.as_view(), name="class-management-add"),
    path("class-management/<int:pk>/update/", views.ClassManagementDetail.as_view(), name="class-management-put"),
    path("announcements/", views.AnnouncementsView.as_view(), name="announcements"),

    # Sponsor api endpoints
    path("sponsor-dashboard/", views.SponsorDashboardView.as_view(), name="sponsor-dashboard"),
    path("payment-history/", views.PaymentHistoryView.as_view(), name="payment-history"),
    path("student-progress/<int:student_id>/", views.StudentProgressView.as_view(), name="student-progress"),
    path("make-payment/", views.MakePaymentView.as_view(), name="make-payment"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("communications/", views.CommunicationView.as_view(), name="communications"),
]
