from django import forms
from django.contrib.auth.models import User
from commanddesk.models import (
    Businesse, Employee, Department)
from .models import KYCData, Expense


class EmployeeCreateForm(forms.ModelForm):
    """
    Form for creating and editing Employee instances.
    This form includes fields for first name, last name, department,
    job title, salary, hourly rate, employment type, hire date,
    phone, email, and employment status.
    """
    class Meta:
        model = Employee
        fields = [
            'first_name', 'last_name', 'department',
            'job_title', 'salary', 'hourly_rate',
            'employment_type', 'hire_date', 'phone', 'email',
            'employment_status'  # Added new field
        ]
        widgets = {
            'hire_date': forms.DateInput(attrs={'type': 'date'}),
            'phone': forms.TextInput(attrs={
                'placeholder': 'e.g. +260 123 456 789',
                'class': 'form-control'
            }),
            'email': forms.EmailInput(attrs={
                'placeholder': 'e.g. name@example.com',
                'class': 'form-control'
            }),
            'salary': forms.NumberInput(attrs={
                'placeholder': 'Monthly salary',
                'class': 'form-control'
            }),
            'hourly_rate': forms.NumberInput(attrs={
                'placeholder': 'Hourly rate (if applicable)',
                'class': 'form-control'
            }),
            'employment_type': forms.Select(attrs={'class': 'form-select'}),
            'employment_status': forms.Select(attrs={'class': 'form-select'}),
        }
        help_texts = {
            'hourly_rate': 'Required only for contract/part-time employees',
            'salary': 'Leave blank for hourly employees',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make most fields optional
        self.fields['department'].required = False
        self.fields['phone'].required = False
        self.fields['email'].required = False
        self.fields['salary'].required = False
        self.fields['hourly_rate'].required = False
        
        # Set default employment status to ACTIVE
        self.fields['employment_status'].initial = Employee.EmploymentStatus.ACTIVE
        
        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'

    def clean(self):
        cleaned_data = super().clean()
        employment_type = cleaned_data.get('employment_type')
        salary = cleaned_data.get('salary')
        hourly_rate = cleaned_data.get('hourly_rate')

        # Validate that either salary or hourly rate is provided
        if not salary and not hourly_rate:
            raise forms.ValidationError(
                "You must provide either a salary or hourly rate."
            )

        # Validate appropriate compensation based on employment type
        if employment_type == Employee.EmploymentType.FULL_TIME and not salary:
            raise forms.ValidationError(
                "Full-time employees typically should have a salary."
            )

        if employment_type in [Employee.EmploymentType.PART_TIME, Employee.EmploymentType.CONTRACT] and not hourly_rate:
            raise forms.ValidationError(
                "Part-time/contract employees typically should have an hourly rate."
            )

        return cleaned_data
    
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