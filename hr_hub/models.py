from decimal import Decimal
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.contrib.auth import get_user_model
from commanddesk.models import Business
User = get_user_model()


class Department(models.Model):
    """Model for Department within a business.
    """
    name = models.CharField(max_length=100)
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='departments')

    def __str__(self):
        return f"{self.name}"


class Employee(models.Model):
    """
    Model for Employee with enhanced termination/status management.
    """

    class EmploymentType(models.TextChoices):
        """
        Employment types for the employee.
        """
        FULL_TIME = 'FULL_TIME', 'Full-Time'
        PART_TIME = 'PART_TIME', 'Part-Time'
        CONTRACT = 'CONTRACT', 'Contract'
        INTERN = 'INTERN', 'Intern'

    class EmploymentStatus(models.TextChoices):
        """
        Employment status for the employee.
        """
        ACTIVE = 'ACTIVE', 'Active'
        ON_LEAVE = 'ON_LEAVE', 'On Leave'
        RESIGNED = 'RESIGNED', 'Resigned'
        TERMINATED = 'TERMINATED', 'Terminated'
        RETIRED = 'RETIRED', 'Retired'
        SUSPENDED = 'SUSPENDED', 'Suspended'

    class TerminationReason(models.TextChoices):
        """
        Termination reasons for the employee.
        """
        RESIGNATION = 'RESIGNATION', 'Resignation'
        TERMINATION = 'TERMINATION', 'Termination'
        RETIREMENT = 'RETIREMENT', 'Retirement'
        DEATH = 'DEATH', 'Death'
        END_OF_CONTRACT = 'END_OF_CONTRACT', 'End of Contract'
        OTHER = 'OTHER', 'Other'

    # Basic Information
    business = models.ForeignKey(Business, on_delete=models.CASCADE,
                                related_name='employees')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    middle_name = models.CharField(max_length=50, blank=True, null=True)
    national_id_number = models.CharField(max_length=20, blank=True, null=True)
    id_document = models.FileField(upload_to='documents/', blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL,
                                   null=True, blank=True)
    job_title = models.CharField(max_length=100)
    phone = models.CharField(max_length=10, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    created_on = models.DateTimeField(auto_now_add=True)
    
    # Employment Details
    hire_date = models.DateField()
    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME
    )
    employment_status = models.CharField(
        max_length=20,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.ACTIVE
    )
    
    # Compensation
    salary = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    hourly_rate = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    account_number = models.CharField(max_length=100, blank=True, null=True)
    
    # Termination Information (null if employee is active)
    termination_date = models.DateField(blank=True, null=True)
    termination_reason = models.CharField(
        max_length=20,
        choices=TerminationReason.choices,
        blank=True,
        null=True
    )
    termination_notes = models.TextField(blank=True, null=True)
    
    # Manager for status transitions
    last_status_change = models.DateTimeField(auto_now_add=True)
    reinstated_date = models.DateField(blank=True, null=True)

    class Meta:
        ordering = ['last_name', 'first_name']
        verbose_name = 'Employee'
        verbose_name_plural = 'Employees'

    def __str__(self):
        basic_pay = f"K{self.salary}/Year" if self.salary else f"{self.hourly_rate}/hr"
        return f"{self.first_name} {self.last_name}- Basic Pay: {basic_pay})- Hired: {self.hire_date}"

    @property
    def employee_id(self):
        """Generate employee ID based on hire date and primary key"""
        return f"EMP-{self.hire_date.strftime('%Y%m')}-{self.pk:04d}"

    @property
    def is_active(self):
        """Backward-compatible property for is_active"""
        return self.employment_status == self.EmploymentStatus.ACTIVE

    def terminate(self, reason, date=None, notes=None):
        """Terminate the employee with the given reason"""
        if not date:
            date = timezone.now().date()
            
        self.employment_status = self.EmploymentStatus.TERMINATED
        self.termination_reason = reason
        self.termination_date = date
        self.termination_notes = notes
        self.last_status_change = timezone.now()
        self.save()

    def resign(self, date=None, notes=None):
        """Mark the employee as resigned"""
        if not date:
            date = timezone.now().date()
            
        self.employment_status = self.EmploymentStatus.RESIGNED
        self.termination_reason = self.TerminationReason.RESIGNATION
        self.termination_date = date
        self.termination_notes = notes
        self.last_status_change = timezone.now()
        self.save()

    def retire(self, date=None, notes=None):
        """Mark the employee as retired"""
        if not date:
            date = timezone.now().date()
            
        self.employment_status = self.EmploymentStatus.RETIRED
        self.termination_reason = self.TerminationReason.RETIREMENT
        self.termination_date = date
        self.termination_notes = notes
        self.last_status_change = timezone.now()
        self.save()

    def reinstate(self, new_hire_date=None, notes=None):
        """Reinstate a previously terminated employee"""
        self.employment_status = self.EmploymentStatus.ACTIVE
        self.termination_reason = None
        self.reinstated_date = timezone.now().date()
        self.termination_notes = notes
        self.last_status_change = timezone.now()
        
        if new_hire_date:
            self.hire_date = new_hire_date
            
        self.save()

    def get_employment_duration(self):
        """Calculate the duration of employment"""
        end_date = self.termination_date if self.termination_date else timezone.now().date()
        return (end_date - self.hire_date).days // 365
    
    @property
    def get_full_name(self):
        """Returns employee fullname"""
        return f"{self.first_name} {self.last_name}"


class PayrollPeriod(models.Model):
    """Model for managing payroll periods."""
    PAYROLL_TYPES = (
        ('weekly', 'Weekly'),
        ('biweekly', 'Biweekly'),
        ('monthly', 'Monthly'),
        ('semimonthly', 'Semimonthly'),
        ('quarterly', 'Quarterly'),
        ('annually', 'Annually'),
    )
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='payroll_periods')
    start_date = models.DateField()
    end_date = models.DateField()
    pay_date = models.DateField()
    payroll_type = models.CharField(max_length=20, choices=PAYROLL_TYPES, default='monthly')
    is_closed = models.BooleanField(default=False)
    created_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                 null=True, related_name='payroll_created')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                 null=True, related_name='payroll_updated')

    class Meta:
        ordering = ['-start_date']
        unique_together = ['business', 'start_date', 'end_date']
        verbose_name = 'Payroll Period'
        verbose_name_plural = 'Payroll Periods'

    def __str__(self):
        return f"{self.start_date} to {self.end_date} ({self.business})"
    
    def get_payroll_records(self):
        """Retrieve all payroll records for this period belonging to the business"""
        return self.payroll_records.select_related('employee').all()

    def get_employee_records(self, employee):
        """Get payroll record for a specific employee in this period"""
        return self.payroll_records.filter(employee=employee).first()

    def total_company_payroll(self):
        """Calculate total gross payroll for all employees in this period"""
        return sum(record.total_earnings() for record in self.get_payroll_records())

    def total_company_deductions(self):
        """Calculate total deductions for all employees in this period"""
        return sum(record.total_deductions() for record in self.get_payroll_records())

    def total_company_net_pay(self):
        """Calculate total net pay for all employees in this period"""
        return self.total_company_payroll() - self.total_company_deductions()

    def close_period(self, user):
        """Mark payroll period as closed"""
        if not self.is_closed:
            self.is_closed = True
            self.updated_by = user
            self.save()
            return True
        return False

    def reopen_period(self, user):
        """Reopen a closed payroll period"""
        if self.is_closed:
            self.is_closed = False
            self.updated_by = user
            self.save()
            return True
        return False

    def is_current_period(self):
        """Check if this is the current payroll period based on today's date"""
        today = timezone.now().date()
        return self.start_date <= today <= self.end_date

    def get_period_display_name(self):
        """Get formatted display name with type and date range"""
        return f"{self.get_payroll_type_display()}: {self.start_date.strftime('%b %d, %Y')} - {self.end_date.strftime('%b %d, %Y')}"

    @classmethod
    def get_current_period(cls, business):
        """Get the current payroll period for a business"""
        today = timezone.now().date()
        return cls.objects.filter(
            business=business,
            start_date__lte=today,
            end_date__gte=today
        ).first()

    @classmethod
    def get_periods_for_company(cls, business, is_closed=None):
        """Get all periods for a business with optional closed status filter"""
        queryset = cls.objects.filter(business=business)
        if is_closed is not None:
            queryset = queryset.filter(is_closed=is_closed)
        return queryset

    @property
    def employee_count(self):
        """Count of employees with records in this period"""
        return self.payroll_records.count()


class PayrollRecord(models.Model):
    """Model for managing payroll records.
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE,
                                 related_name='payroll_records')
    payroll_period = models.ForeignKey(PayrollPeriod, on_delete=models.CASCADE,
                                       related_name='payroll_records')
    created_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                 null=True, related_name='payroll_records_added')

    # Allowances
    transport_allowance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    housing_allowance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    meal_allowance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    commission = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Deductions
    federal_tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    state_tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    social_security = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    medicare = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    health_insurance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    retirement_contributions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    def save(self, *args, **kwargs):
        """Override save to ensure proper calculations"""
        self.full_clean()  # Validate model before saving
        super().save(*args, **kwargs)

    def get_pay_frequency_multiplier(self):
        """Get multiplier based on payroll type for salaried employees"""
        payroll_type = self.payroll_period.payroll_type
        multipliers = {
            'weekly': 52,
            'biweekly': 26,
            'semimonthly': 24,
            'monthly': 12,
            'quarterly': 4,
            'annually': 1
        }
        return multipliers.get(payroll_type, 26)  # Default to biweekly

    def regular_pay(self):
        """Calculate regular pay based on salary or hourly rate"""
        if self.employee.salary:
            # For salaried employees, divide annual salary by pay frequency
            return self.employee.salary / self.get_pay_frequency_multiplier()
        else:
            # For hourly employees
            return self.employee.hourly_rate * self.hours_worked

    def overtime_pay(self):
        """Calculate overtime pay"""
        if self.employee.hourly_rate:
            return self.employee.hourly_rate * Decimal(1.5) * self.overtime_hours
        return Decimal('0.00')

    def total_earnings(self):
        """Calculates an employee's total earnings"""
        return (
            self.regular_pay() + 
            self.overtime_pay() + 
            self.bonus + 
            self.commission + 
            self.other_earnings + self.meal_allowance +
            self.housing_allowance +
            self.transport_allowance
        )

    def total_taxes(self):
        """Calculate total tax deductions"""
        return self.federal_tax + self.state_tax + self.social_security + self.medicare

    def total_benefit_deductions(self):
        """Calculate total benefit deductions"""
        return self.health_insurance + self.retirement_contributions

    def total_deductions(self):
        """Calculates total deductions for the employee"""
        return self.total_taxes() + self.total_benefit_deductions() + self.other_deductions

    def net_pay(self):
        """Calculates the net pay for the employee"""
        return self.total_earnings() - self.total_deductions()

    def get_earnings_breakdown(self):
        """Return a dictionary of earnings breakdown"""
        return {
            'regular_pay': self.regular_pay(),
            'overtime_pay': self.overtime_pay(),
            'bonus': self.bonus,
            'commission': self.commission,
            'other_earnings': self.other_earnings
        }

    def get_deductions_breakdown(self):
        """Return a dictionary of deductions breakdown"""
        return {
            'taxes': self.total_taxes(),
            'benefits': self.total_benefit_deductions(),
            'other_deductions': self.other_deductions
        }

    def __str__(self):
        return f"Payroll Record for {self.employee} ({self.payroll_period})"
