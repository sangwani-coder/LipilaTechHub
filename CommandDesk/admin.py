from django.contrib import admin
from smartskool.models import Parent, Student, Payment, Communication
from api.models import PaymentRequest, DisbursementRequest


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

@admin.register(Communication)
class CommunicationAdmin(admin.ModelAdmin):
    list_display = ("title", "parent", "date")
