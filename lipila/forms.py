from django.contrib.auth import get_user_model
from django import forms
from decimal import Decimal
from commanddesk.models import Employee, Department, PayrollRecord, PayrollPeriod
from lipila.utils import get_business_profile
from .models import Expense
from .models import ZpayUser, Collection

User = get_user_model()

class ZpayUserForm(forms.ModelForm):
    class Meta:
        model = ZpayUser
        fields = ['employee', 'login_id', 'password']
        widgets = {
            'password': forms.PasswordInput(),
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)

        if business_profile:
            # exclude users already linked to a Zpay
            existing_users = ZpayUser.objects.values_list(
                'employee_id', flat=True)
            self.fields['employee'].queryset = (
                Employee.objects.filter(company=business_profile)
                .exclude(id__in=existing_users)
            )
            
class ZpayUserLoginForm(forms.Form):
    login_id = forms.CharField(max_length=100, label="Login ID")
    password = forms.CharField(widget=forms.PasswordInput)


class CollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ['wallet_type', 'payer', 'amount', 'reference']
        widgets = {
            'wallet_type': forms.Select(attrs={'class': 'form-select'}),
            'payer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0967223344'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control'}),
            'reference': forms.TextInput(attrs={'class': 'form-control'}),
        }


class AddPayrollRecordForm(forms.ModelForm):
    """Form to manage payroll record creation and updating
    """
    class Meta:
        model = PayrollRecord
        fields = [
            'employee', 'hours_worked', 'overtime_hours', 'transport_allowance', 'housing_allowance',
            'bonus', 'commission', 'other_earnings', 'federal_tax', 'state_tax','meal_allowance',
            'social_security', 'medicare', 'health_insurance',
            'retirement_contributions', 'other_deductions'
        ]
        widgets = {
            'hours_worked': forms.NumberInput(attrs={'step': '0.01'}),
            'overtime_hours': forms.NumberInput(attrs={'step': '0.01'}),
            'bonus': forms.NumberInput(attrs={'step': '0.01'}),
            'commission': forms.NumberInput(attrs={'step': '0.01'}),
            'other_earnings': forms.NumberInput(attrs={'step': '0.01'}),
            'federal_tax': forms.NumberInput(attrs={'step': '0.01'}),
            'state_tax': forms.NumberInput(attrs={'step': '0.01'}),
            'social_security': forms.NumberInput(attrs={'step': '0.01'}),
            'medicare': forms.NumberInput(attrs={'step': '0.01'}),
            'health_insurance': forms.NumberInput(attrs={'step': '0.01'}),
            'retirement_contributions': forms.NumberInput(attrs={'step': '0.01'}),
            'other_deductions': forms.NumberInput(attrs={'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        self.payroll_period = kwargs.pop('payroll_period', None)
        super().__init__(*args, **kwargs)
        company = get_business_profile(self.request.user)
        
        if self.request and hasattr(self.request.user, 'businesse_entities'):
            
            if self.payroll_period:
                # Get IDs of employees already in this payroll period
                existing_employee_ids = self.payroll_period.payroll_records.values_list('employee_id', flat=True)
                
                # Exclude the current record's employee (if editing an existing record)
                if self.instance and self.instance.pk:
                    existing_employee_ids = existing_employee_ids.exclude(pk=self.instance.employee_id)
                
                # Filter employees to only active employees not already in this payroll period
                self.fields['employee'].queryset = Employee.objects.filter(
                    company=company,
                    employment_status='ACTIVE'
                ).exclude(
                    id__in=existing_employee_ids
                )
            else:
                # If no payroll period is set (shouldn't happen in edit form), just show active employees
                self.fields['employee'].queryset = Employee.objects.filter(
                    company=company,
                    employment_status='ACTIVE'
                )

        # Set allowances and deduction fields as not required
        optional_fields = [
            'hours_worked', 'overtime_hours', 'transport_allowance', 'housing_allowance',
            'bonus', 'commission', 'other_earnings', 'federal_tax', 'state_tax', 'meal_allowance',
            'social_security', 'medicare', 'health_insurance',
            'retirement_contributions', 'other_deductions'
        ]
        for field in optional_fields:
            self.fields[field].required = False
        

class PayrollRecordEditForm(forms.ModelForm):
    class Meta:
        model = PayrollRecord
        fields = [
            'employee', 'hours_worked', 'overtime_hours', 'transport_allowance', 'housing_allowance',
            'bonus', 'commission', 'other_earnings', 'federal_tax', 'state_tax','meal_allowance',
            'social_security', 'medicare', 'health_insurance',
            'retirement_contributions', 'other_deductions'
        ]
    
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        company = get_business_profile(self.request.user)
        
        if self.request and hasattr(self.request.user, 'businesse_entities'):
            # Get the current payroll period instance from the form instance
            payroll_period = self.instance.payroll_period if self.instance else None
            
            if payroll_period:
                # Get IDs of employees already in this payroll period
                existing_employee_ids = payroll_period.payroll_records.values_list('employee_id', flat=True)
                
                # Exclude the current record's employee (if editing an existing record)
                if self.instance and self.instance.pk:
                    existing_employee_ids = existing_employee_ids.exclude(pk=self.instance.employee_id)
                
                # Filter employees to only active employees not already in this payroll period
                self.fields['employee'].queryset = Employee.objects.filter(
                    company=company,
                    employment_status='ACTIVE'
                ).exclude(
                    id__in=existing_employee_ids
                )
            else:
                # If no payroll period is set (shouldn't happen in edit form), just show active employees
                self.fields['employee'].queryset = Employee.objects.filter(
                    company=company,
                    employment_status='ACTIVE'
                )
        # Set allowances and deduction fields as not required
        # and initial values
        optional_fields = [
            'hours_worked', 'overtime_hours', 'transport_allowance', 'housing_allowance',
            'bonus', 'commission', 'other_earnings', 'federal_tax', 'state_tax', 'meal_allowance',
            'social_security', 'medicare', 'health_insurance',
            'retirement_contributions', 'other_deductions'
        ]
        for field in optional_fields:
            self.fields[field].required = False
            self.fields[field].initial = 0.0


    def save(self, commit=True):
        payroll_record = super().save(commit=False)
        
        # List of all numeric fields that should default to 0.0 if None
        numeric_fields = [
            'transport_allowance', 'housing_allowance', 'meal_allowance',
            'bonus', 'commission', 'other_earnings',
            'federal_tax', 'state_tax', 'social_security',
            'medicare', 'health_insurance', 'retirement_contributions',
            'other_deductions', 'hours_worked', 'overtime_hours'
        ]
        
        # Set all numeric fields to 0.0 if they're None
        for field in numeric_fields:
            if getattr(payroll_record, field) is None:
                setattr(payroll_record, field, Decimal('0.0'))
        
        if commit:
            payroll_record.save()
        
        return payroll_record


class PayrollPeriodForm(forms.ModelForm):
    """
    Form for creating and updating Payrollperiod instances.
    """
    class Meta:
        model = PayrollPeriod
        fields = ['start_date', 'end_date', 'payroll_type', 'pay_date']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'pay_date': forms.DateInput(attrs={'type': 'date'}),
            'payroll_type': forms.Select(attrs={'class': 'form-control'}),
        }
        
class EmployeeForm(forms.ModelForm):
    """
    Form for creating and updating Employee instances.
    """
    class Meta:
        model = Employee
        fields = [
            'first_name', 'middle_name', 'last_name', 'date_of_birth', 'national_id_number', 'id_document',
            'department',
            'job_title', 'salary', 'hourly_rate',
            'employment_type', 'hire_date', 'phone', 'email',
            'employment_status', 'termination_date', 'termination_reason', 'termination_notes'
        ]
        widgets = {
            'hire_date': forms.DateInput(attrs={'type': 'date'}),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'termination_date': forms.DateInput(attrs={'type': 'date'}),
            'phone': forms.TextInput(attrs={'placeholder': 'e.g. +260 123 456 789'}),
            'email': forms.EmailInput(attrs={'placeholder': 'e.g. name@example.com'}),
            'termination_notes': forms.Textarea(attrs={'rows': 3}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'employment_type': forms.Select(attrs={'class': 'form-control'}),
            'termination_reason': forms.Select(attrs={'class': 'form-control'}),
            'national_id_number': forms.TextInput(attrs={'placeholder': 'e.g. 123456/78/1'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Make most fields optional
        optional_fields = [
            'department', 'phone', 'email', 'salary',
            'hourly_rate', 'termination_date', 'termination_reason',
            'termination_notes'
        ]
        for field in optional_fields:
            self.fields[field].required = False
        
        # Set initial employment status to ACTIVE if creating new employee
        if not self.instance.pk:
            self.fields['employment_status'].initial = Employee.EmploymentStatus.ACTIVE

    def clean(self):
        cleaned_data = super().clean()
        employment_status = cleaned_data.get('employment_status')
        termination_date = cleaned_data.get('termination_date')
        termination_reason = cleaned_data.get('termination_reason')

        # If employee is being terminated, require termination details
        if employment_status in [
            Employee.EmploymentStatus.TERMINATED,
            Employee.EmploymentStatus.RESIGNED,
            Employee.EmploymentStatus.RETIRED
        ]:
            if not termination_date:
                self.add_error('termination_date', 'Termination date is required for this status')
            if not termination_reason:
                self.add_error('termination_reason',
                               'Termination reason is required for this status')

        return cleaned_data

class EmployeeQuickCreateForm(forms.ModelForm):
    """
    Form for quickly creating an Employee instance.
    """
    class Meta():
        """Exclude some fields for quick creation"""
        model = Employee
        fields = [
            'first_name',  'middle_name', 'last_name', 'date_of_birth',
            'national_id_number', 'department',
            'job_title', 'employment_type', 'hire_date'
        ]

        widgets = {
            'hire_date': forms.DateInput(attrs={'type': 'date'}),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'employment_type': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['department'].required = False
        self.fields['hire_date'].required = False
        self.fields['employment_type'].required = False
        self.fields['national_id_number'].required = False
        self.fields['date_of_birth'].required = False


class DepartmentCreateForm(forms.ModelForm):
    """Handles creation of a department.
    """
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
