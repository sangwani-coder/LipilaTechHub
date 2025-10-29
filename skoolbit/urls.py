from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [
    # Events
    path("events/", views.event_list, name="event_list"),
    path("events/create/", views.event_create, name="event_create"),
    path("events/<int:pk>/edit/", views.event_update, name="event_update"),
    path("events/<int:pk>/delete/", views.event_delete, name="event_delete"),
    # Teachers
    path("teachers/", views.teacher_list, name="teacher_list"),
    path("teachers/add/", views.teacher_create, name="teacher_create"),
    path("teachers/<int:pk>/edit/", views.teacher_update, name="teacher_update"),
    path("teachers/<int:pk>/delete/", views.teacher_delete, name="teacher_delete"),
    path("teachers/<int:pk>/", views.teacher_detail, name="teacher_detail"),
    # Users
    path("users/", views.user_list, name="user_list"),
    path("users/add/", views.user_create, name="user_create"),
    path("users/<int:pk>/", views.user_detail, name="user_detail"),
    path("users/<int:pk>/edit/", views.user_update, name="user_update"),
    path("users/<int:pk>/delete/", views.user_delete, name="user_delete"),
    # Students
    path("students/", views.student_list, name="student_list"),
    path("students/add/", views.student_create, name="student_create"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("students/<int:pk>/edit/", views.student_update, name="student_update"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),
    # Guardians
    path("guardians/", views.guardian_list, name="guardian_list"),
    path("guardians/add/", views.add_guardian, name="guardian_create"),
    path("guardians/<int:pk>/", views.guardian_detail, name="guardian_detail"),
    path("guardians/<int:pk>/delete/", views.guardian_delete, name="guardian_delete"),
    path("assign-guardian-to-pupil/<int:pk>", views.assign_guardian_to_pupil, name="assign_guardian_to_pupil"),
    path("assign-existing-user/", views.assign_existing_guardian, name="assign_existing_guardian"),
    # Subjects
    path("subjects/", views.subject_list, name="subject_list"),
    path("subjects/create/", views.subject_create, name="subject_create"),
    path("subjects/<int:pk>/edit/", views.subject_update, name="subject_update"),
    # Fee
    path("fees/", views.fee_list, name="fee_list"),
    path("fees/create/", views.fee_create_unlinked, name="fee_create_unlinked"),
    path("fees/assign/", views.fee_assign_classes, name="fee_assign_classes"),

    path("fees/add/<int:pk>/single", views.classlevel_add_fee, name="fee_create"),
    path("fees/<int:pk>/edit/", views.fee_update, name="fee_update"),
     # Academic Sessions
    path("sessions/", views.session_list, name="session_list"),
    path("sessions/create/", views.session_create, name="session_create"),
    path("sessions/<int:pk>/edit/", views.session_update, name="session_update"),

    # Terms
    path("terms/", views.term_list, name="term_list"),
    path("terms/create/", views.term_create, name="term_create"),
    path("terms/<int:pk>/edit/", views.term_update, name="term_update"),

    # Class Levels
    path("classlevels/", views.classlevel_list, name="classlevel_list"),
    path("classlevels/create/", views.classlevel_create, name="classlevel_create"),
    path("classlevels/<int:pk>/edit/", views.classlevel_update, name="classlevel_update"),
    path("classlevels/<int:pk>/fees/", views.classlevel_fees, name="classlevel_fees"),
    path("classlevels/<int:pk>/details/", views.classlevel_detail, name="classlevel_detail"),
    path("classlevels/<int:pk>/students/", views.classlevel_students, name="classlevel_students"),
    # School Profile
    path('school/<int:pk>/edit/', views.school_profile_update, name="school_profile_update"),
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('select-role/', views.role_selection, name='role_selection'),
    path('teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('guardian/', views.guardian_dashboard, name='guardian_dashboard'),
    path('guardian/skoolbit', views.guardian_dashboard_system_wide, name='guardian_system_dashboard'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
