from django.contrib import admin
from smartskool.models import (
    Payment, Student, Classroom,
    Announcement, School, UserSchool, Transaction
)
from api.models import PaymentRequest, DisbursementRequest


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display =  ['id', 'payment', 'amount', 'status', 'reference', 'payer_msisdn', 'wallet_type']
    search_fields = ("payment", "payer_msisdn", 'status')

@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("school_name", "school_id", "school_address", "school_phone", "school_email", "owner", "created_at")
    search_fields = ("school_name", "owner__username")


@admin.register(UserSchool)
class UserSchoolAdmin(admin.ModelAdmin):
    list_display = ("user", "school", "role", "date_joined")
    search_fields = ("user__username", "school__name", "role")
    list_filter = ("role",)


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


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("sponsor", 'first_name', 'last_name', 'date_of_birth', 'sex', "classroom", 'school',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("student", "payment_number", "amount_due", "created_at", "status", "school", "term", "purpose")
    # list_filter = ("status",)
    search_fields = ("sponsor__user__username",)


admin.site.site_header == "Lipila Hub"
admin.site.site_title == "Lipila Hub"