from django.urls import path

from . import (views, views_school_user_manager, views_transactions, views_manage_school,
               views_school_billing, views_loan_vendor)

urlpatterns = [
     # User auth and account management endpoints
    path('authentication/userisauthenticated/',
         views_school_user_manager.IsAuthenticatedView.as_view(), name="is-authenticated"),
    path('authentication/logout/',
         views_school_user_manager.LogoutView.as_view(), name="logout"),
    path('authentication/add/school/', views_school_user_manager.SignupSchoolView.as_view(),
         name='signup_school'),
    path('authentication/add/user/', views_school_user_manager.SignupUserView.as_view(),
         name='signup_user'),
    path('authentication/login/member/',
         views_school_user_manager.RegularUserLoginView.as_view(), name='login_member'),
    path('authentication/login/root/', views_school_user_manager.RootUserLoginView.as_view(),
         name='login_root'),
    # Loan vendor endpoints
    path('loans/add/vendor/',
         views_loan_vendor.RegisterLoanVendorView.as_view(), name="loan-vendor"),
    path('loans/request/', views_loan_vendor.RequestLoanView.as_view(), name="loan"),
    path('loans/repayment/', views_loan_vendor.LoanRepaymentView.as_view(),
         name="loan-repayment"),
    # API status
    path('api/status/', views.StatusCheckView.as_view(), name='api-status'),

    # Assign a user to a school role
    path("assign-user-to-school/", views_school_user_manager.AssignUserToSchoolView.as_view(),
         name="assign-user-to-school"),

    # School Management API endpoints
    path("schools/dashboard/<int:school_id>/", views.AdminDashboardView.as_view(),
         name="admin-dashboard"),
    #     Get all users matching role
    path("schools/<int:school_id>/<str:role>/users/",
         views_manage_school.UserManagementView.as_view(), name="user-management"),
    # Sponsor Managment API endpoints
    path("sponsor-dashboard/", views.SponsorDashboardView.as_view(),
         name="sponsor-dashboard"),

    # Managing students, classrooms endpoints
    path('add-student/', views_manage_school.AddStudentView.as_view(),
         name='add_student'),
    # Get all students in a school
    path("schools/<int:school_id>/students/",
         views_manage_school.ManageStudentsView.as_view(), name="manage-students"),
    # Update or delete a student
    path("students/<int:student_id>/",
         views_manage_school.ManageStudentsView.as_view(), name="manage-students-detail"),
    #     Get all classrooms at a school
    path("schools/<int:school_id>/classrooms/",
         views_manage_school.ClassManagementView.as_view(), name="class-management"),
    #     Create a classroom
    path("schools/<int:school_id>/create/classroom/",
         views_manage_school.ClassManagementView.as_view(), name="class-management-add"),
    #     Update of delete  a classroom
    path("classrooms/<int:classroom_id>/",
         views_manage_school.ClassManagementDetail.as_view(), name="class-management-detail"),

    # School Billing management endpoints
    # Create billing for a single student
    path('schools/billing/', views_school_billing.CreatePaymentView.as_view(),
         name='create_billing'),
    #  Create billing for the whole class
    path('schools/billing/batch/', views_school_billing.CreateClassPaymentsView.as_view(),
         name='create_batch_billing'),
    #     Get all bills created by a school
    path('schools/<int:school_id>/billing/',
         views_school_billing.ListPaymentsView.as_view(), name='list_payments'),

    # Manage transactions endpoints
    path("transaction/payment/batch/", views_transactions.BatchTransactionCreateView.as_view(),
         name="create_batch_transaction"),
    path("transaction/history/",
         views_transactions.TransactionHistory.as_view(), name="transaction_history"),
    # Student progress
    path("student-progress/<int:student_id>/",
         views.StudentProgressView.as_view(), name="student-progress"),
    path("communications/", views.CommunicationView.as_view(), name="communications"),
]
