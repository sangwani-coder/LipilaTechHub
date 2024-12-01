from django.urls import path

from . import views

urlpatterns = [
    # API status
    path('api/status/', views.StatusCheckView.as_view(), name='api-status'),
    # Authentication
    path('signup/', views.SignupView.as_view(), name='signup'),
    path('login/', views.LoginView.as_view(), name='login'),
    # School Management API endpoints
    path("assign-user-to-school/", views.AssignUserToSchoolView.as_view(), name="assign-user-to-school"),
    path("admin-dashboard/", views.AdminDashboardView.as_view(), name="admin-dashboard"),
    path("payment-management/", views.PaymentManagementView.as_view(), name="payment-management"),
    # Managing sponsors endpoints
    path('manage-sponsors/<int:school_id>/', views.ManageSponsorView.as_view(), name='manage_sponsor'),
    path('manage-sponsors/<int:pk>/detail/', views.ManageSponsorDetail.as_view(), name='manage_sponsor_detail'),
    path("assign-sponsor-to-school/", views.AssignSponsorToSchoolView.as_view(), name="assign-sponsor-to-school"),
    # Managing students endpoints
    path('add-student/', views.AddStudentView.as_view(), name='add_student'),
    path("manage-students/<int:school_id>/", views.ManageStudentsView.as_view(), name="manage-students"),
    path("manage-students/<int:student_id>/", views.ManageStudentsView.as_view(), name="delete-student"),
    # Managing teachers endpoints
    path("teacher-management/", views.TeacherManagementView.as_view(), name="teacher-management"),
    # Managign classrooms endpoints
    path("class-management/<int:school_id>/", views.ClassManagementView.as_view(), name="class-management"),
    path("class-management/<int:school_id>/create/", views.ClassManagementView.as_view(), name="class-management-add"),
    path("class-management/<int:pk>/update/", views.ClassManagementDetail.as_view(), name="class-management-put"),
    # Managing Announcements endpoints
    path("announcements/", views.AnnouncementsView.as_view(), name="announcements"),

    # Sponsor Managment API endpoints
    path("sponsor-dashboard/", views.SponsorDashboardView.as_view(), name="sponsor-dashboard"),
    # Payment management enpoints
    path('create-payment/', views.CreatePaymentView.as_view(), name='create_payment'),
    path('list-payments/<int:school_id>', views.ListPaymentsView.as_view(), name='list_payments'),
    # Student progress
    path("student-progress/<int:student_id>/", views.StudentProgressView.as_view(), name="student-progress"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("communications/", views.CommunicationView.as_view(), name="communications"),
]
