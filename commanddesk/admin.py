from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django import forms
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError
from django.contrib.contenttypes.admin import GenericTabularInline
from lipila.models import Collection
from .models import Business, Testimonial, Promotion
from sales.models import Document, DocumentItem, PartnerBill
from accounts_manager.models import User
from skoolbit.models import SchoolProfile, Pupil


@admin.register(Pupil)
class PupilAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'admission_number',
                    'class_level', 'date_of_admission', 'guardian', 'is_active')
    list_filter = ('class_level', 'is_active')
    search_fields = ('first_name', 'last_name', 'admission_number', 'guardian__guardian__user__email')
    ordering = ('admission_number',)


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


class UserCreationForm(forms.ModelForm):
    """A form for creating new users. Includes all the required
    fields, plus a repeated password."""

    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(
        label="Password confirmation", widget=forms.PasswordInput
    )

    class Meta:
        model = User
        fields = ["email", "role", "business", ]

    def clean_password2(self):
        # Check that the two password entries match
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        # Save the provided password in hashed format
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    """A form for updating users. Includes all the fields on
    the user,
    """
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = User
        fields = ["email", "password", "business", "is_active", "role"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin class for User model using Django's BaseUserAdmin so the custom
    add_form (with password1/password2) is used and passwords are hashed.
    """
    form = UserChangeForm
    add_form = UserCreationForm
    list_display = ('email', 'first_name', 'role',
                    'last_name', 'is_active', 'is_staff', 'business')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {
         'fields': ('first_name', 'last_name', 'business', 'role')}),
        ('Permissions', {'fields': ('is_active', 'is_staff',
         'is_superuser', 'groups', 'user_permissions')}),
    )
    # Fieldsets for adding a new user
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'role', 'business', 'password1', 'password2'),
        }),
    )
    search_fields = ('email', 'first_name', 'last_name', 'role', 'business')
    list_filter = ('is_active', 'is_staff')
    ordering = ('email',)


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
    list_display = ("document_number", "client", "tax",
                    "total_amount", "status",
                    "created_on", "updated_at")
    readonly_fields = ("total_amount",)
    list_filter = ("document_number",)
    search_fields = ("document_number", "name")


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    """
    Admin class for Business model. Includes actions to
    mark businesses as verified, premium, active, or deactivate accounts.
    """
    list_display = (
        "name",
        "admin",
        "unique_id",
        "address",
        "primary_phone",
        "district",
        "email_address",
        "category",
        "is_verified",
        "is_active",
        "is_premium",
    )
    list_filter = ("is_verified", "is_active", "is_premium", "category")
    # Grouping related fields together
    fieldsets = (
        (None, {
            'fields': ('name', 'category', 'tax_id_number',
                       'pacra_registration_number', 'tag_line', 'nickname', 'logo')
        }),
        ('Administration', {
            'fields': ('admin', 'is_verified', 'is_active', 'is_premium')
        }),
        ('Contact Information', {
            'fields': ('address', 'address_2', 'province', 'district',
                       'primary_phone', 'secondary_phone', 'email_address', 'website')
        }),
        ('Financial Information', {
            'fields': (
                'bank_name', 'bank_branch', 'bank_account_name',
                'bank_account_number', 'mobile_money_provider',
                'mobile_money_account_name', 'mobile_money_number')
        }),

    )

    search_fields = ("name", "admin__email")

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
