from django.urls import path

from . import views, views_transactions

urlpatterns = [
    # API status
    path('api/status/', views.StatusCheckView.as_view(), name='api-status'),
    # Authentication
    path('signup/school/', views.SignupSchoolView.as_view(), name='signup_school'),
    path('signup/user/', views.SignupUserView.as_view(), name='signup_user'),
    path('login/', views.RegularUserLoginView.as_view(), name='login'),
    path('login/root/', views.RootUserLoginView.as_view(), name='login_root'),
    # School Management API endpoints
    path("assign-user-to-school/", views.AssignUserToSchoolView.as_view(),
         name="assign-user-to-school"),
    path("admin-dashboard/", views.AdminDashboardView.as_view(),
         name="admin-dashboard"),
    path("payment-management/", views.PaymentManagementView.as_view(),
         name="payment_management"),
    # Managing students endpoints
    path('add-student/', views.AddStudentView.as_view(), name='add_student'),
    path("manage-students/<int:school_id>/",
         views.ManageStudentsView.as_view(), name="manage-students"),
    path("manage-students/<int:student_id>/",
         views.ManageStudentsView.as_view(), name="delete-student"),
    # Managign classrooms endpoints
    path("class-management/<int:school_id>/",
         views.ClassManagementView.as_view(), name="class-management"),
    path("class-management/<int:school_id>/create/",
         views.ClassManagementView.as_view(), name="class-management-add"),
    path("class-management/<int:pk>/update/",
         views.ClassManagementDetail.as_view(), name="class-management-put"),
    # Manage transactions
    path("transaction/payment/batch/", views_transactions.BatchTransactionCreateView.as_view(),
         name="create_batch_transaction"),
    path("transaction/history",
         views_transactions.TransactionHistory.as_view(), name="transaction_history"),
    # Sponsor Managment API endpoints
    path("sponsor-dashboard/", views.SponsorDashboardView.as_view(),
         name="sponsor-dashboard"),
    # Payment management enpoints
    path('create-payment/', views.CreatePaymentView.as_view(), name='create_payment'),
    path('create-payment/bulky/', views.CreateClassPaymentsView.as_view(),
         name='create_bulky_payment'),
    path('list-payments/<int:school_id>',
         views.ListPaymentsView.as_view(), name='list_payments'),
    # Student progress
    path("student-progress/<int:student_id>/",
         views.StudentProgressView.as_view(), name="student-progress"),
    path("communications/", views.CommunicationView.as_view(), name="communications"),
]
