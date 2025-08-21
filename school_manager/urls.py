from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

# Custom modules
from . import views


urlpatterns = [
    # 
    path("subjects/", views.subject_list, name="subject_list"),
    path("subjects/create/", views.subject_create, name="subject_create"),
    path("subjects/<int:pk>/edit/", views.subject_update, name="subject_update"),
    # Fee
    path("fees/", views.fee_list, name="fee_list"),
    path("fees/create/", views.fee_create, name="fee_create"),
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
    # School Profile
    path('school/<int:pk>/edit/', views.school_profile_update, name="school_profile_update"),
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
