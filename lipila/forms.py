from django import forms
from django.contrib.auth.models import User
from commanddesk.models import (
    Businesse, Employee, Department)
from .models import KYCData, Expense


class EmployeeCreateForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = [
            'first_name', 'last_name', 'department',
            'job_title', 'salary', 'hourly_rate',
            'employment_type', 'hire_date', 'phone', 'email']
        # display the hire_date as date filed in template
        widgets = {
            'hire_date': forms.DateInput(attrs={'type': 'date'}),
            'phone': forms.TextInput(attrs={'placeholder': 'e.g. +260 123 456 789'}),
            'email': forms.EmailInput(attrs={'placeholder': 'e.g. name@example.com'}),
        }

class DepartmentCreateForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name']

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['category', 'amount', 'date', 'description']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class KYCEditForm(forms.ModelForm):
    class Meta:
        model = KYCData
        fields = [
            "id_document",
            'id_number',
            "id_type",
            "address",
            "district",
            "province",
            "primary_mobile",
            "secondary_mobile",
            "digital_photo",
            'mobile_money_account_name',
            'mobile_money_number',
        ]
        widgets = {
            'address': forms.Textarea(attrs={'rows': 1}),
        }


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        # make email readonly
        widgets = {
            'email': forms.TextInput(attrs={'readonly': 'readonly'}),
        }


class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match")


class BusinesseForm(forms.ModelForm):
    class Meta:
        model = Businesse
        fields = [
            "name",
            'nickname',
            "address",
            "phone",
            "province",
            "district",
            "email",
            "category",
            'website',
            'logo',
            'tax_id_number',
            'pacra_registration_number',
            'bank_name',
            'bank_branch',
            'bank_account_name',
            'bank_account_number',
            'mobile_money_provider',
            'mobile_money_account_name',
            'mobile_money_number',
        ]

        widgets = {
            'address': forms.Textarea(attrs={'rows': 1}),
        }
        labels = {
            'name': 'Legal Business Name',
            'address': 'Physical Address',
            'phone': 'Phone Number',
            'category': 'Business Category',
            'website': 'Website',
            'logo': 'Logo',
            'tax_id_number': 'Tax ID Number',
            'pacra_registration_number': 'PACRA Registration Number',
            'nickname': 'Nickname',
        }

# create basic Business Form for signup
class BusinessSignupForm(forms.ModelForm):
    class Meta:
        model = Businesse
        fields = [
            "name",
            "address",
            "province",
            "district",
            "category",
        ]

        widgets = {
            'address': forms.Textarea(attrs={'rows': 1}),
        }
        labels = {
            'name': 'Legal Business Name',
            'address': 'Physical Address',
            'phone': 'Phone Number',
            'category': 'Business Category',
        }