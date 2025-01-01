from django.contrib import admin
from smartskool.models import (
    Payment, Student, Classroom,
    Announcement, School, SchoolTeacherSponsor,
    Loan, LoanVendor, LoanRepayment
)
from api.models import PaymentRequest, DisbursementRequest
from lipila.models import Businesse
from .models import Transaction, Withdrawal
from lipila_sdk.models import AppRegistration


@admin.register(AppRegistration)
class AppRegistrationAdmin(admin.ModelAdmin):
    list_display = ["name", "app_id", "owner", "created_at", "is_authorized"]
    search_fields = ("name", "owner__username")


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ['id', 'owner', 'amount', 'status', 'created_at', 'processed_at',
                    'reference',]
    search_fields = ("owner", 'status')

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['id', 'owner', 'amount', 'status', 'created_at',
                    'reference', 'payer_msisdn', 'wallet_type', 'description']
    search_fields = ("owner", 'status')

    
@admin.register(Businesse)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ("business_name", "business_id", "business_address",
                    "business_phone", "business_email", "owner", "created_at")
    search_fields = ("business_name", "owner__username")


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ["borrower", "lendor", "amount", "interest_rate",
                    "status", "created_at", "purpose", "authorized"]


@admin.register(LoanVendor)
class LoanVendorAdmin(admin.ModelAdmin):
    list_display = ["user", "name", "vendor_id",
                    "min_amount", "max_amount", "a_t_a_t", "phone"]
    search_fields = ("user", "name")


@admin.register(LoanRepayment)
class LoanRepaymentAdmin(admin.ModelAdmin):
    list_display = ["loan", "amount", "date", "repayment_status"]


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("school_name", "school_id", "school_address",
                    "school_phone", "school_email", "owner", "created_at")
    search_fields = ("school_name", "owner__username")


@admin.register(SchoolTeacherSponsor)
class SchoolTeacherSponsorAdmin(admin.ModelAdmin):
    list_display = ("user", "school", "role", "date_joined")
    search_fields = ("user__username", "school__name", "role")
    list_filter = ("role",)


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("name", "grade", "teacher", "school", "tuition_fee", "capacity")
    search_fields = ("name", "grade", "school")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "created_by", "date")
    search_fields = ("title", "created_by__username")


@admin.register(PaymentRequest)
class PaymentRequestAdmin(admin.ModelAdmin):
    list_display = ("api_user", "payer", "amount", "status", "transaction_id", "user_reference_id")


@admin.register(DisbursementRequest)
class DisbursementRequestAdmin(admin.ModelAdmin):
    list_display = ("api_user", "payee", "amount", "status")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("sponsor", 'first_name', 'last_name', 'tuition_fee',
                    'date_of_birth', 'sex', "classroom", 'school',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("student", "payment_number", "amount_due",
                    "created_at", "status", "school", "term", "purpose")
    # list_filter = ("status",)
    search_fields = ("sponsor__user__username",)


admin.site.site_header = "Lipila Hub"
admin.site.site_title = "Lipila Hub"
