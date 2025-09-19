from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline

from api.models import PaymentRequest, DisbursementRequest
from lipila.models import (
    BusinessPayLaterSetting,
    UserPayLaterAccount,
    LipilaPromotionDiscount,
    PayLaterTransaction,
    PayLaterFee,
)
from lipila.models import KYCData, Expense, Budget, ZpayUser, Collection
from .models import (
    Transaction, Document, DocumentItem, Businesse, Bill,
    Testimonial, Promotion, Employee, Department,
    )
from accounts_manager.models import User

@admin.register(ZpayUser)
class ZpayUserAdmin(admin.ModelAdmin):
    list_display=('user', 'login_id')

@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ('user', 'payer')

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """
    Admin class for User model.
    """
    list_display = ('username', 'email', 'first_name', 'user_type', 'last_name', 'is_active', 'is_staff', 'company')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'user_type', 'company')
    list_filter = ('is_active', 'is_staff')

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    """
    Admin class for Employee model.
    """
    list_display = (
        'first_name', 'last_name', 'department',
        'job_title', 'salary', 'hourly_rate',
        'employment_type', 'hire_date', 'phone',
        'email', 'employment_status'
    )
    list_filter = ('department', 'employment_type')
    search_fields = ('first_name', 'last_name', 'email')

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    """
    Admin class for Department model.
    """
    list_display = ('name', 'business')
    list_filter = ('business',)
    search_fields = ('name',)

@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    """
    Admin class for Promotion model.
    """ 
    list_display = ('name', 'promo_type', 'start_date',
                    'end_date', 'is_active')
    list_filter = ('promo_type', 'all_businesses', 'valid_days')
    filter_horizontal = ('eligible_businesses',)
    search_fields = ('name', 'description')


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    """
    Admin class for Testimonial model.
    """
    list_display = ["name", "email", "rating",
                    "created_on", "rating", "is_approved"]
    search_fields = ["name", "email"]
    list_filter = ["rating"]

    def approve(self, _request, queryset):
        """
        Mark selected testimonials as approved.
        """
        queryset.update(is_approved=True)
    actions = [approve]


class DocumentItemInline(GenericTabularInline):
    """
    Inline class for DocumentItem model.
    """
    model = DocumentItem
    extra = 1
    can_delete = True

@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    """
    Admin class for Bill model.
    """
    inlines = [DocumentItemInline]
    list_display = (
        'bill_to', 'bill_number',
        'from_date', 'to_date',
        'reference', 'status'
        )


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """
    Admin class for Document model.
    """
    inlines = [DocumentItemInline]
    list_display = ("document_number", "customer", "tax",
                    "discount", "total_amount", "status",
                    "created_on", "updated_at")
    readonly_fields = ("total_amount",)
    list_filter = ("document_number",)
    search_fields = ("document_number", "name")


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    """
    Admin class for Budget model.
    """
    list_display = ('user', 'total_budget', 'month')

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    """
    Admin class for Expense model.
    """
    list_display = ('user', 'category', 'amount', 'date')
    list_filter = ('category', 'date')
    search_fields = ('user__username', 'description')


@admin.register(KYCData)
class KYCDataAdmin(admin.ModelAdmin):
    """
    Admin class for KYCData model.
    """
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
    search_fields = ("user__username", "primary_mobile",
                     "district", "province")
    list_filter = ("id_type", "province")


@admin.register(PayLaterFee)
class PayLaterFeeAdmin(admin.ModelAdmin):
    """
    Admin class for PayLaterFee model.
    """
    list_display = [
        "fixed_amount",
        "percentage_amount",
        "created_on",
    ]


@admin.register(LipilaPromotionDiscount)
class LipilaPromotionDiscountAdmin(admin.ModelAdmin):
    """
    Admin class for LipilaPromotionDiscount model.
    """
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
    """
    Admin class for BusinessPayLaterSetting model.
    """
    list_display = [
        "business",
        "max_credit_limit",
        "used_credit",
        "max_purchases",
        "created_on",
        "updated_at",
    ]
    search_fields = ("business__name",)


@admin.register(UserPayLaterAccount)
class UserPayLaterAccountAdmin(admin.ModelAdmin):
    """
    Admin class for UserPayLaterAccount model.
    """
    list_display = [
        "user",
        "credit_limit",
        "used_credit",
        "outstanding_balance",
        "created_on",
        "updated_at",
    ]
    search_fields = ("user__username",)


@admin.register(PayLaterTransaction)
class PayLaterTransactionAdmin(admin.ModelAdmin):
    """
    Admin class for PayLaterTransaction model.
    """
    list_display = [
        "user",
        "business",
        "amount",
        "processing_fee",
        "created_on",
        "status",
    ]
    search_fields = ("user__username", "business__name")

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """
    Admin class for Transaction model.
    """
    list_display = [
        "owner",
        "amount",
        "status",
        "created_on",
        "related_entity",
        "reference",
        "payer_msisdn",
        "payee_msisdn",
        "description",
        "transaction_type",
    ]
    search_fields = ("owner", "status",
                     "transaction_type", "reference")
    list_filter = ("status", "transaction_type")

    def make_successful(self, _request, queryset):
        """
        Mark selected transactions as successful.
        """
        queryset.update(status="successful")

    def make_failed(self, _request, queryset):
        """
        Mark selected transactions as failed.
        """
        queryset.update(status="failed")
    actions = [make_successful, make_failed]

                                          
@admin.register(Businesse)
class BusinessAdmin(admin.ModelAdmin):
    """
    Admin class for Businesse model.
    """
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
        "mobile_money_provider",
        'mobile_money_account_name',
        'mobile_money_number',
    )
    search_fields = ("name", "owner__username")

    def make_verified(self, _request, queryset):
        """
        Mark selected businesses as verified.
        """
        queryset.update(is_verified=True)

    def make_premium(self, _request, queryset):
        """
        Mark selected businesses as premium.
        """
        queryset.update(is_premium=True)

    def make_active(self, _request, queryset):
        """
        Mark selected businesses as active.
        """
        queryset.update(is_active=True)

    def deactivate_account(self, _request, queryset):
        """
        Deactivate selected accounts.
        """
        queryset.update(is_active=False)

    actions = [make_verified, make_premium,
               make_active, deactivate_account]

@admin.register(PaymentRequest)
class PaymentRequestAdmin(admin.ModelAdmin):
    """
    Admin class for PaymentRequest model.
    """
    list_display = (
        "api_user",
        "payer",
        "created_on",
        "updated_at",
        "amount",
        "status",
        "transaction_id",
        "user_reference_id",
    )
    list_filter = ("status",)

@admin.register(DisbursementRequest)
class DisbursementRequestAdmin(admin.ModelAdmin):
    """
    Admin class for DisbursementRequest model.
    """
    list_display = (
        "api_user",
        "payee",
        "created_on",
        "updated_at",
        "amount",
        "status",
        "transaction_id",
        "user_reference_id",
    )

admin.site.site_header = "Lipila Business Suite"
admin.site.site_title = "LBS"
admin.site.index_title = "Welcome to the Lipila Business Suite Admin"
admin.site.enable_nav_sidebar = False
