from django.contrib import admin
from smartskool.models import (
    Payment, Student, Teacher, Classroom,
    Announcement, Parent
)
from api.models import PaymentRequest, DisbursementRequest


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("user", "subject", "phone", "date_hired")
    search_fields = ("user__username", "subject")


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("name", "grade", "teacher")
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


@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "address")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "grade")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("parent", "amount", "date", "status")
    list_filter = ("status",)
    search_fields = ("parent__user__username",)
