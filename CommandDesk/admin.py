from django.contrib import admin
from smartskool.models import (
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
    PayLaterFee,
)
from .models import Transaction, Invoice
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
        "paid_at"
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

@admin.register(AppRegistration)
class AppRegistrationAdmin(admin.ModelAdmin):
    list_display = ["name", "unique_id", "owner", "created_at", "is_verified"]
    search_fields = ("name", "owner__username")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = [
        "owner",
        "amount",
        "status",
        "created_at",
        "related_entity",
        "reference",
        "payer_msisdn",
        "payee_msisdn",
        "description",
        "transaction_type",
    ]
    search_fields = ("owner", "status", "transaction_type", "reference")
    list_filter = ("status", "transaction_type")
    def make_successful(self, request, queryset):
        """
        Mark selected transactions as successful.
        """
        queryset.update(status="successful")

    def make_failed(self, request, queryset):
        """
        Mark selected transactions as failed.
        """
        queryset.update(status="failed")
    make_failed.short_description = "Mark as failed"
    make_successful.short_description = "Mark as successful"
    actions = [make_successful, make_failed]

                                          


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
    list_filter = ("status",)

@admin.register(DisbursementRequest)
class DisbursementRequestAdmin(admin.ModelAdmin):
    list_display = (
        "api_user",
        "payee",
        "created_at",
        "updated_at",
        "amount",
        "status",
        "transaction_id",
        "user_reference_id",
    )


admin.site.site_header = "Lipila Hub"
admin.site.site_title = "Lipila Hub"
