from django.contrib import admin
from smartskool.models import (
    PrimaryStudent,
    CollegePayment,
    Classroom,
    CollegeStudent,
    Announcement,
    School,
    Teacher,
    Sponsor,
    PrimaryPayment,
    Loan,
    LoanVendor,
    LoanRepayment,
)
from api.models import PaymentRequest, DisbursementRequest
from lipila.models import (
    Businesse,
    BusinessPayLaterSetting,
    UserPayLaterAccount,
    LipilaPromotionDiscount,
    PayLaterTransaction,
    PosTransaction,
    PosTransaction,
    PayLaterFee,
)
from .models import Collection, Withdrawal, Balance, Invoice
from lipila_sdk.models import AppRegistration
from lipila.models import KYCData, Expense, Budget

@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ('user', 'total_budget', 'month')

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'amount', 'date')
    list_filter = ('category', 'date')
    search_fields = ('user__username', 'description')


@admin.register(KYCData)
class KYCDataAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "id_type",
        "id_number",
        "primary_mobile",
        "district",
        "province",
        'is_verified',
        'mobile_money_account_name',
        'mobile_money_number',
    ]
    search_fields = ("user__username", "primary_mobile", "district", "province")
    list_filter = ("id_type", "province")


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = [
        "invoice_number",
        "bill_to",
        "uuid",
        "amount",
        "name",
        "due_date",
        "status",
        "created_at",
    ]
    search_fields = ("invoice_number",)


@admin.register(PayLaterFee)
class PayLaterFeeAdmin(admin.ModelAdmin):
    list_display = [
        "fixed_amount",
        "percentage_amount",
        "created_at",
    ]


@admin.register(LipilaPromotionDiscount)
class LipilaPromotionDiscountAdmin(admin.ModelAdmin):
    list_display = [
        "business",
        "discount_type",
        "value",
        "start_time",
        "end_time",
        "max_purchases",
        "active_days",
        "usage_count",
    ]
    search_fields = ("business__name",)


@admin.register(BusinessPayLaterSetting)
class BusinessPayLaterSettingAdmin(admin.ModelAdmin):
    list_display = [
        "business",
        "max_credit_limit",
        "used_credit",
        "max_purchases",
        "created_at",
        "updated_at",
    ]
    search_fields = ("business__name",)


@admin.register(UserPayLaterAccount)
class UserPayLaterAccountAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "credit_limit",
        "used_credit",
        "outstanding_balance",
        "created_at",
        "updated_at",
    ]
    search_fields = ("user__username",)


@admin.register(PayLaterTransaction)
class PayLaterTransactionAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "business",
        "amount",
        "processing_fee",
        "created_at",
        "status",
    ]
    search_fields = ("user__username", "business__name")


@admin.register(PosTransaction)
class PosTransactionAdmin(admin.ModelAdmin):
    list_display = [
        "business",
        "receipt_number",
        "cost",
        "cash",
        "created_at",
        "status",
    ]
    search_fields = ("business__name",)


@admin.register(Balance)
class BalanceAdmin(admin.ModelAdmin):
    list_display = ("user", "available_balance", "total_collections", "last_updated")
    search_fields = ("user__username",)


@admin.register(AppRegistration)
class AppRegistrationAdmin(admin.ModelAdmin):
    list_display = ["name", "unique_id", "owner", "created_at", "is_verified"]
    search_fields = ("name", "owner__username")


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = [
        "owner",
        "amount",
        "account_number",
        "status",
        "created_at",
        "reference",
    ]
    search_fields = ("owner", "status")


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = [
        "owner",
        "amount",
        "status",
        "created_at",
        "related_entity",
        "reference",
        "payer_msisdn",
        "description",
    ]
    search_fields = ("owner", "status")


@admin.register(Businesse)
class BusinessAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "unique_id",
        "address",
        "phone",
        "province",
        "district",
        "email",
        "category",
        "owner",
        "is_verified",
        "is_active",
        "is_premium",
        'mobile_money_account_name',
        'mobile_money_number',
    )
    search_fields = ("name", "owner__username")


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = [
        "borrower",
        "lendor",
        "amount",
        "interest_rate",
        "status",
        "created_at",
        "purpose",
        "authorized",
    ]


@admin.register(LoanVendor)
class LoanVendorAdmin(admin.ModelAdmin):
    list_display = [
        "owner",
        "name",
        "unique_id",
        "min_loan_amount",
        "max_loan_amount",
        "a_t_a_t",
        "phone",
        "category",
    ]
    search_fields = ("user", "name")


@admin.register(LoanRepayment)
class LoanRepaymentAdmin(admin.ModelAdmin):
    list_display = ["loan", "amount", "date", "repayment_status"]


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "id",
        "address",
        "phone",
        "email",
        "category",
        "owner",
        "created_at",
    )
    search_fields = ("name", "owner__username")


@admin.register(Teacher)
class TeacherSponsorAdmin(admin.ModelAdmin):
    list_display = ("user__username", "school", "role", "date_joined")
    search_fields = ("user__username", "role")
    list_filter = ("role",)


@admin.register(Sponsor)
class SponsorAdmin(admin.ModelAdmin):
    list_display = ("user__username", "school", "role", "date_joined")
    search_fields = ("user__username", "role")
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
    list_display = (
        "api_user",
        "payer",
        "created_at",
        "updated_at",
        "amount",
        "status",
        "transaction_id",
        "user_reference_id",
    )


@admin.register(DisbursementRequest)
class DisbursementRequestAdmin(admin.ModelAdmin):
    list_display = ("api_user", "payee", "amount", "status")


@admin.register(PrimaryStudent)
class PrimaryStudentAdmin(admin.ModelAdmin):
    list_display = (
        "sponsor",
        "first_name",
        "last_name",
        "tuition_fee",
        "date_of_birth",
        "sex",
        "classroom",
        "school",
    )


@admin.register(CollegeStudent)
class CollegeStudentAdmin(admin.ModelAdmin):
    list_display = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "tuition_fee",
        "date_of_birth",
        "sex",
        "classroom",
        "school",
    )


@admin.register(PrimaryPayment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "payee",
        "payment_number",
        "amount_due",
        "created_at",
        "status",
        "payee__school",
        "description",
        "purpose",
    )
    search_fields = ("payee__user__username",)


@admin.register(CollegePayment)
class CollegePaymentAdmin(admin.ModelAdmin):
    list_display = (
        "payee",
        "payment_number",
        "amount_due",
        "created_at",
        "status",
        "payee__school",
        "description",
        "purpose",
    )
    search_fields = ("payee__user__username",)


admin.site.site_header = "Lipila Hub"
admin.site.site_title = "Lipila Hub"
