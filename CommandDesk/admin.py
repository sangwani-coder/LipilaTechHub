from django.contrib import admin
from smartskool.models import (
    Payment, Student, Teacher, Classroom,
    Announcement, Sponsor, School, UserSchool, SponsorSchool
)
from api.models import PaymentRequest, DisbursementRequest



@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("name", "school_id", "address", "phone", "email", "owner", "created_at")
    search_fields = ("name", "owner__username")


@admin.register(UserSchool)
class UserSchoolAdmin(admin.ModelAdmin):
    list_display = ("user", "school", "role", "date_joined")
    search_fields = ("user__username", "school__name", "role")
    list_filter = ("role",)



@admin.register(SponsorSchool)
class SponsorSchoolAdmin(admin.ModelAdmin):
    list_display = ("user", "school", "role", "date_joined")
    search_fields = ("user__username", "school__name", "role")
    list_filter = ("role",)


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("user", "subject", "phone", "date_hired")
    search_fields = ("user__username", "subject")


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("name", "grade", "teacher", "school")
    search_fields = ("name", "grade")
    list_filter = ("grade",)


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "created_by", "date")
    search_fields = ("title", "created_by__username")


@admin.register(PaymentRequest)
class PaymentRequestAdmin(admin.ModelAdmin):
    list_display = ("api_user", "payer", "amount", "status")


@admin.register(DisbursementRequest)
class DisbursementRequestAdmin(admin.ModelAdmin):
    list_display = ("api_user", "payee", "amount", "status")


@admin.register(Sponsor)
class SponsorAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "address")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("sponsor", 'first_name', 'last_name', 'date_of_birth', 'sex', "classroom", 'school',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("student", "amount", "date", "status", "school")
    list_filter = ("status",)
    search_fields = ("sponsor__user__username",)
