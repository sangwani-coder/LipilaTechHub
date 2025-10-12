from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline
from lipila.models import Collection
from .models import Business, Testimonial, Promotion
from sales.models import Document, DocumentItem, PartnerBill
from accounts_manager.models import User
from skoolbit.models import SchoolProfile


@admin.register(SchoolProfile)
class SchoolProfileAdmin(admin.ModelAdmin):
    list_display = [
            'is_tertiary', 'name', 'type', 'management_type', 'motto',
            'logo', 'address', 'city', 'country', 'postal_code', 'primary_phone',
            'secondary_phone', 'email', 'website',
            'established_date', 'about', 'currency'
        ]


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ('business', 'payer')


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """
    Admin class for User model.
    """
    list_display = ('username', 'email', 'first_name', 'user_type',
                    'last_name', 'is_active', 'is_staff', 'business')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'user_type', 'business')
    list_filter = ('is_active', 'is_staff')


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


@admin.register(PartnerBill)
class BillAdmin(admin.ModelAdmin):
    """
    Admin class for Partner bill model.
    """
    inlines = [DocumentItemInline]
    list_display = (
        'business', 'bill_number',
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
                    "total_amount", "status",
                    "created_on", "updated_at")
    readonly_fields = ("total_amount",)
    list_filter = ("document_number",)
    search_fields = ("document_number", "name")

                    
@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    """
    Admin class for Business model.
    """
    list_display = (
        "name",
        "unique_id",
        "address",
        "primary_phone",
        "secondary_phone",
        "province",
        "district",
        "email_address",
        "category",
        "admin",
        "is_verified",
        "is_active",
        "is_premium",
        "mobile_money_provider",
        'mobile_money_account_name',
        'mobile_money_number',
    )
    search_fields = ("name", "admin__username")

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

admin.site.site_header = "Lipila Business Suite"
admin.site.site_title = "LBS"
admin.site.index_title = "Lipila Business Suite Admin"
admin.site.enable_nav_sidebar = False
