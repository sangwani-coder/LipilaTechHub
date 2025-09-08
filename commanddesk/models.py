
from dis import disco
import random
import uuid
from decimal import Decimal
from datetime import datetime
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.utils.timezone import now
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.core.validators import MinValueValidator, MaxValueValidator
from .globals import MOBILE_MONEY_PROVIDERS
from zambia_geo.utils import get_province_choices, get_city_choices
from django.contrib.auth import get_user_model
User = get_user_model()


class BaseEntityManager(models.Manager):
    """Custom manager for generating unique IDs for entities.
    """
    def generate_unique_id(self):
        """
        Generates a unique ID for the entity.
        This method ensures that the generated ID is unique across all instances of the model.
        """
        while True:
            unique_id = f"{random.randint(100000, 999999)}"
            if not self.model.objects.filter(unique_id=unique_id).exists():
                return unique_id


class BusinessEntity(models.Model):
    """
    Abstract base model for entities like School, Business, and AppRegistration.
    """

    objects = BaseEntityManager()
    unique_id = models.CharField(
        max_length=6, unique=True, editable=False, blank=True
    )  # 6-digit unique ID
    name = models.CharField(max_length=255)
    # Province field
    province = models.CharField(
        max_length=50,
        choices=get_province_choices(),
        blank=True,
        null=True
    )
    
    # City field that depends on province
    district = models.CharField(
        max_length=50,
        choices=get_city_choices(),
        blank=True,
        null=True
    )
    address = models.TextField()
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    website = models.URLField(blank=True, null=True)
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="%(class)s_entities",
        verbose_name="Administrator",
    )
    created_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        """
        Meta class for defining model-level options.
        Attributes:
            abstract (bool): Indicates whether the model is abstract. If set to True, 
                             this model will not be used to create any database table. 
                             Instead, it is meant to be used as a base class for other models.
        """
        abstract = True

    def __str__(self):
        return f"{self.name} - {self.unique_id}"


class Transaction(models.Model):
    """
    Model for handling transactions.
    """
    TRANSACTION_TYPE_CHOICES = [
        ("collection", "Collection"),
        ("withdrawal", "Withdrawal"),
        ("disbursement", "Disbursement"),
    ]
    TRANSACTION_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("successful", "Successful"),
        ("failed", "Failed"),
        ("rejected", "Rejected"),
    ]

    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="transactions"
    )
    payer = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="payouts"
    )
    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, null=True, blank=True
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    related_entity = GenericForeignKey("content_type", "object_id")

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_on = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=100, unique=True)
    payer_msisdn = models.CharField(max_length=10, null=True, blank=True)
    payee_msisdn = models.CharField(max_length=10, null=True, blank=True)
    description = models.CharField(max_length=250, null=True, blank=True)

    transaction_type = models.CharField(max_length=15, choices=TRANSACTION_TYPE_CHOICES)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS_CHOICES, default="pending"
    )
    wallet_type = models.CharField(
        max_length=20,
        choices=[("airtel", "Airtel"),('ussd', 'USSD'), ("mtn", "MTN")],
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.transaction_type.capitalize()} - {self.owner} - {self.amount}"

    def save(self, *args, **kwargs):
        """
        Automatically handle business logic when a transaction is successful.
        """
        if self.status == "successful" and self.transaction_type == "withdrawal":
            if self.get_available_balance(self.owner) < self.amount:
                raise ValueError("Insufficient balance for withdrawal.")

        super().save(*args, **kwargs)

    @staticmethod
    def get_monthly_revenue(user):
        """
        Returns the total amount of successful collections for a user.
        """
        return (
            Transaction.objects.filter(
                owner=user, transaction_type="collection", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_monthly_revenue_for_period(user, start_date, end_date):
        """
        Returns the total amount of successful collections for a user within a specified period.
        """
        return (
            Transaction.objects.filter(
                owner=user,
                transaction_type="collection",
                status="successful",
                created_on__range=[start_date, end_date],
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_total_payments(user):
        """
        Returns the total amount of successful payments for a user.
        """
        return (
            Transaction.objects.filter(
                payer=user, transaction_type="payment", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_total_disbursements(user):
        """
        Returns the total amount of successful disbursements for a user.
        """
        return (
            Transaction.objects.filter(
                owner=user, transaction_type="disbursement", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_available_balance(user):
        """
        Calculates the dynamically available balance: Total Collections - Total Disbursements.
        """
        return Transaction.get_monthly_revenue(
            user
        ) - Transaction.get_total_disbursements(user)

    @staticmethod
    def get_total_withdrawals(user):
        """
        Returns the total amount of successful withdrawals for a user.
        """
        return (
            Transaction.objects.filter(
                owner=user, transaction_type="withdrawal", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )


class Businesse(BusinessEntity):
    """
    Model to staore business information
    """
    BUSINESS_CATEGORY = (
    ("retail", "Retail"),
    ("food_beverage", "Food & Beverage"),
    ("professional_services", "Professional Services"),
    ("health_wellness", "Health & Wellness"),
    ("education", "Education"),
    ("technology", "Technology"),
    ("finance_insurance", "Finance & Insurance"),
    ("manufacturing", "Manufacturing"),
    ("construction", "Construction"),
    ("real_estate", "Real Estate"),
    ("hospitality", "Hospitality"),
    ("entertainment", "Entertainment"),
    ("arts_culture", "Arts & Culture"),
    ("nonprofit", "Non-Profit"),
    ("transportation", "Transportation"),
    ("agriculture", "Agriculture"),
    ("energy_utilities", "Energy & Utilities"),
    ("telecommunications", "Telecommunications"),
    ("ecommerce", "E-Commerce"),
    ("consulting", "Consulting"),
    ("marketing_advertising", "Marketing & Advertising"),
    ("legal", "Legal Services"),
    ("automotive", "Automotive"),
    ("beauty_personal_care", "Beauty & Personal Care"),
    ("home_improvement", "Home Improvement"),
    ("sports_recreation", "Sports & Recreation"),
    ("publishing_media", "Publishing & Media"),
    ("logistics", "Logistics & Supply Chain"),
    ("environmental", "Environmental Services"),
    ("government", "Government"),
    ("other", "Other"),
    )
    nickname = models.CharField(max_length=100, blank=True, null=True)
    tag_line = models.CharField(max_length=100, blank=True, null=True)
    category = models.CharField(max_length=55, choices=BUSINESS_CATEGORY)
    tax_id_number = models.CharField(max_length=100, blank=True, null=True)
    pacra_registration_number = models.CharField(max_length=100, blank=True, null=True)
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    bank_account_number = models.CharField(max_length=100, blank=True, null=True)
    bank_branch = models.CharField(max_length=100, blank=True, null=True)
    bank_account_name = models.CharField(max_length=100, blank=True, null=True)
    pay_later_enabled = models.BooleanField(default=False)
    discount_enabled = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_premium = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    mobile_money_provider = models.CharField(max_length=15, choices=MOBILE_MONEY_PROVIDERS, blank=True, null=True)
    mobile_money_number = models.CharField(max_length=15, blank=True, null=True)
    mobile_money_account_name = models.CharField(max_length=100, blank=True, null=True)
    logo = models.ImageField(upload_to='business_logos/', blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = Businesse.objects.generate_unique_id()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name}"


class Promotion(models.Model):
    """
    Model for managing promotions and discounts.
    """
    PROMO_TYPES = (
        ('fixed', 'Fixed Amount'),
        ('percentage', 'Percentage'),
    )
    
    DAY_CHOICES = (
        ('mon', 'Monday'),
        ('tue', 'Tuesday'),
        ('wed', 'Wednesday'),
        ('thu', 'Thursday'),
        ('fri', 'Friday'),
        ('sat', 'Saturday'),
        ('sun', 'Sunday'),
        ('all', 'All Days'),
    )
    
    name = models.CharField(max_length=100)
    description = models.TextField()
    promo_type = models.CharField(max_length=10, choices=PROMO_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    percentage = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        null=True, blank=True
    )
    
    # Eligibility criteria
    all_businesses = models.BooleanField(default=False)
    eligible_businesses = models.ManyToManyField('Businesse', blank=True)
    min_transaction_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Minimum transaction amount to qualify"
    )
    
    # Timing
    start_date = models.DateField()
    end_date = models.DateField()
    valid_days = models.CharField(
        max_length=3, choices=DAY_CHOICES, default='all',
        help_text="Specific day(s) the promotion is valid"
    )
    
    # Usage limits
    max_uses = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Maximum number of times this promo can be used (leave blank for unlimited)"
    )
    current_uses = models.PositiveIntegerField(default=0)
    
    created_on = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.promo_type})"

    def is_active(self):
        """Check if the promotion is currently active.
        """
        today = timezone.now().date()
        return self.start_date <= today <= self.end_date

    def check_day_eligibility(self, date=None):
        """Check if the promotion is valid for a specific day.
        Args:
            date (str): The date to check in 'YYYY-MM-DD' format. If None, uses the current date.
        Returns:
            bool: True if the promotion is valid for the given date, False otherwise.
        """
        if self.valid_days == 'all':
            return True
        
        date_obj = datetime.strptime(date, '%Y-%m-%d') if date else datetime.now()
        return date_obj.strftime('%a').lower() == self.valid_days

    def apply_discount(self, amount):
        """
        Apply the discount to a given amount based on the promotion type.
        Args:
            amount (Decimal): The original amount to apply the discount to.
        Returns:
            Decimal: The amount after applying the discount.
        """
        if self.promo_type == 'fixed':
            return amount - self.amount
        elif self.promo_type == 'percentage':
            return amount * (1 - (self.percentage / 100))
        return amount

    class Meta:
        """
        Meta class for defining model-level options.
        """
        ordering = ['-start_date']


class Bill(models.Model):
    """
    Model for managing bills.
    """
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )

    TAX_CALCULATION_CHOICES = (
        ('reverse', 'reverse'),
        ('forward', 'forward'),
    )

    bill_to = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='bills')
    bill_number = models.CharField(max_length=50, unique=False, null=True, blank=True)
    reference = models.CharField(max_length=50, null=True, blank= True)
    created_on = models.DateTimeField(auto_now_add=True)
    from_date = models.DateTimeField()
    to_date = models.DateTimeField()
    status = models.CharField(
        max_length=10,
        choices=[("pending", "Pending"), ("paid", "Paid")],
        default="pending",
    )
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    items = GenericRelation("DocumentItem", related_query_name="invoice")
    tax_calc_type = models.CharField(max_length=10, choices=TAX_CALCULATION_CHOICES, default='forward')
    tax = models.DecimalField(max_digits=5, decimal_places=2, default=0)


    @property
    def total_amount(self):
        """Calculate the total amount by summing up all items"""
        return sum(item.total_amount for item in self.items.all())

    def __str__(self):
        return f"{self.bill_number} - {self.total_amount}"

    def generate_unique_id(self):
        """generates a unique id for the bill"""
        while True:
            unique_id = f"{random.randint(100000, 999999)}"
            if not Bill.objects.filter(bill_number=unique_id).exists():
                return unique_id
    def is_overdue(self):
        return self.status == "pending" and now() > self.to_date
    
    def is_paid(self):
        return self.status == "paid"
    
    def is_pending(self):
        return self.status == "pending"

    def is_cancelled(self):
        return self.status == "cancelled"
            
    def save(self, *args, **kwargs):
        if not self.bill_number:
            self.bill_number = self.generate_unique_id()
        super().save(*args, **kwargs)


class Customer(models.Model):
    """
    Model for Customer with basic information.
    """
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='customers')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=10, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    created_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                   null=True, related_name='customers_added')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                   null=True, related_name='customers_updates')


    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Testimonial(models.Model):
    """
    Model managing customer testimonial
    """
    name = models.CharField(max_length=100, verbose_name="Your Name")
    email = models.EmailField(verbose_name="Your Email")
    message = models.TextField(verbose_name="Your Testimonial")
    rating = models.PositiveIntegerField(
        choices=[(1, '1 Star'), (2, '2 Stars'), (3, '3 Stars'), (4, '4 Stars'), (5, '5 Stars')],
        verbose_name="Rating"
    )
    created_on = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False, verbose_name="Approved")


    # Optional: Link to an authenticated user (if available)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="testimonials")

    def __str__(self):
        return f"Testimonial by {self.name} ({self.rating} stars)"

    class Meta:
        verbose_name = "Testimonial"
        verbose_name_plural = "Testimonials"


class Department(models.Model):
    """Model for Department within a business.
    """
    name = models.CharField(max_length=100)
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='departments')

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
    company = models.ForeignKey(Businesse, on_delete=models.CASCADE,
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
    company = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='payroll_periods')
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
        unique_together = ['company', 'start_date', 'end_date']
        verbose_name = 'Payroll Period'
        verbose_name_plural = 'Payroll Periods'

    def __str__(self):
        return f"{self.start_date} to {self.end_date} ({self.company})"
    
    def get_payroll_records(self):
        """Retrieve all payroll records for this period belonging to the company"""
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
    def get_current_period(cls, company):
        """Get the current payroll period for a company"""
        today = timezone.now().date()
        return cls.objects.filter(
            company=company,
            start_date__lte=today,
            end_date__gte=today
        ).first()

    @classmethod
    def get_periods_for_company(cls, company, is_closed=None):
        """Get all periods for a company with optional closed status filter"""
        queryset = cls.objects.filter(company=company)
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


class Document(models.Model):
    """
    Stores data for Invoice, Quote or Receipt documents.
    """
    class DocumentType(models.TextChoices):
        INVOICE = "INVOICE", _("Invoice")
        QUOTE = "QUOTE", _("Quote")
        RECEIPT = "RECEIPT", _("Receipt")
        PURCHASE_ORDER = "PURCHASE_ORDER", _("Purchase Order")
        SALES_ORDER = "SALES_ORDER", _("Sales Order")

    class InvoiceStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        READY = "READY", _("Ready")
        PENDING = "PENDING", _("Pending")
        PAID = "PAID", _("Paid")
        OVERDUE = "OVERDUE", _("Overdue")
        PARTIALLY_PAID = "PARTIALLY_PAID", _("Partially Paid")

    class QuoteStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        SENT = "SENT", _("Sent")
        ACCEPTED = "ACCEPTED", _("Accepted")
        READY = "READY", _("Ready")
        EXPIRED = "EXPIRED", _("Expired")
        CANCELLED = "CANCELLED", _("Cancelled")
        CONVERTED = "CONVERTED", _("Converted to Invoice")

    class PurchaseOrderStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        SENT = "SENT", _("Sent")
        ACCEPTED = "ACCEPTED", _("Accepted")

    class SalesOrderStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        SENT = "SENT", _("Sent")
        ACCEPTED = "ACCEPTED", _("Accepted")
        READY = "READY", _("Ready")
        CANCELLED = "CANCELLED", _("Cancelled")


    class ReceiptStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        PAID = "PAID", _("Paid")
        CANCELLED = "CANCELLED", _("Cancelled")

    class Discount(models.Model):
        DISCOUNT_TYPES = [
            ('percentage', 'Percentage'),
            ('fixed', 'Fixed Amount'),
        ]
        discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
        value = models.DecimalField(max_digits=6, decimal_places=2)  # e.g., 10 for 10% or 50 for K50
        
    
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )

    TAX_CALCULATION_CHOICES = (
        ('reverse', 'reverse'),
        ('forward', 'forward'),
    )

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    document_number = models.CharField(max_length=12, unique=True, editable=False)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="documents"
    )
    customer = models.ForeignKey(
        "Customer", on_delete=models.SET_NULL, null=True, related_name="documents"
    )
    document_type = models.CharField(
        max_length=20, choices=DocumentType.choices, default=DocumentType.INVOICE
    )
    description = models.TextField(blank=True, null=True)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    due_date = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=10)
    created_on = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    items = GenericRelation("DocumentItem", related_query_name="document", blank=True, null=True)
    tax_calc_type = models.CharField(max_length=10, choices=TAX_CALCULATION_CHOICES, default='forward')
    tax = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount = models.OneToOneField(Discount, on_delete=models.SET_NULL, null=True, blank=True, related_name='document')
    # add terms and notes fields
    terms = models.TextField(blank=True, null=True, verbose_name="Terms and Conditions")
    notes = models.TextField(blank=True, null=True, verbose_name="Notes")
    prepared_by = models.CharField(blank=True, null=True, max_length=100, verbose_name="Prepared By")

    def __str__(self):
        # return date and time from created at
        return f"{self.document_type}-{self.document_number} - K{self.total_amount}"

    @property
    def total_amount(self):
        """
        Sums up all invoices created by user matching given status
        returns:
        total_amount: Total amount of invoices
        """
        return sum(item.total_amount for item in self.items.all())


    @property
    def is_overdue(self):
        if self.document_type == self.DocumentType.INVOICE:
            return self.due_date and now() > self.due_date and self.status == self.InvoiceStatus.PENDING
        elif self.document_type == self.DocumentType.QUOTE:
            return self.due_date and now() > self.due_date and self.status == self.QuoteStatus.SENT
        return False

    def save(self, *args, **kwargs):
        if not self.document_number:
            last_document = Document.objects.filter(document_type=self.document_type).order_by("id").last()
            new_number = 1 if not last_document else last_document.id + 1
            # prefix the doc number with Q if Quote, I if Invoice, R if Receipt
            if self.document_type == self.DocumentType.INVOICE:
                self.document_number = f"INV-{new_number:06d}"
            elif self.document_type == self.DocumentType.QUOTE:
                self.document_number = f"QUO-{new_number:06d}"
            elif self.document_type == self.DocumentType.RECEIPT:
                self.document_number = f"REC-{new_number:06d}"
            elif self.document_type == self.DocumentType.PURCHASE_ORDER:
                self.document_number = f"PO-{new_number:06d}"
            elif self.document_type == self.DocumentType.SALES_ORDER:
                self.document_number = f"SO-{new_number:06d}"
            else:
                raise ValueError('Unsupported Document type specified')
        
        if self.document_type == self.DocumentType.INVOICE:
            if self.status not in dict(self.InvoiceStatus.choices):
                self.status = self.InvoiceStatus.DRAFT
        elif self.document_type == self.DocumentType.QUOTE:
            if self.status not in dict(self.QuoteStatus.choices):
                self.status = self.QuoteStatus.DRAFT
        elif self.document_type == self.DocumentType.PURCHASE_ORDER:
            if self.status not in dict(self.PurchaseOrderStatus.choices):
                self.status = self.PurchaseOrderStatus.DRAFT
        elif self.document_type == self.DocumentType.SALES_ORDER:
            if self.status not in dict(self.SalesOrderStatus.choices):
                self.status = self.SalesOrderStatus.DRAFT
        elif self.document_type == self.DocumentType.RECEIPT:
            if self.status not in dict(self.ReceiptStatus.choices):
                self.status = self.ReceiptStatus.PENDING

        super().save(*args, **kwargs)

class InvoicePayment(models.Model):
    """
    Model for managing payments made against invoices.
    """
    invoice = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='payments')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(blank=True, null=True)
    payment_method = models.CharField(max_length=50, blank=True, null=True)
    reference_number = models.CharField(max_length=100, blank=True, null=True)
    tax_amount = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    status = models.CharField(
        max_length=10,
        choices=[("pending", "Pending"), ("completed", "Completed"), ("failed", "Failed")],
        default="completed"
    )
    

    def __str__(self):
        return f"Payment of {self.subtotal} for {self.invoice.document_number} on {self.payment_date}"
    
    def save(self, *args, **kwargs):
        """Override save to ensure proper calculations"""
        if int(self.subtotal) <= 0:
            raise ValueError("Payment amount must be greater than zero")
        
        # generate a reference number if not provided
        if not self.reference_number:
            self.reference_number = f"PAY-{self.invoice.document_number}-{self.payment_date.strftime('%Y%m%d%H%M%S')}"
        
        # Ensure the payment does not exceed the invoice total
        if int(self.subtotal) > int(self.invoice.total_amount):
            raise ValueError("Payment amount cannot exceed invoice total amount")

        # Ensure additional payments on same invoice does not exceed the invoive total
        total_payments = sum(payment.subtotal for payment in self.invoice.payments.all())
        if int(total_payments) + int(self.subtotal) > int(self.invoice.total_amount):
            raise ValueError("Total payments cannot exceed invoice total amount")
        
        super().save(*args, **kwargs)

    
    @property
    def is_partial_payment(self):
        """Check if this payment is a partial payment"""
        return self.invoice.total_amount > self.subtotal
        
    @property
    def is_full_payment(self):
        """Check if this payment covers the full invoice amount"""
        return self.invoice.total_amount <= self.subtotal
    
    @property
    def remaining_balance(self):
        """Calculate the remaining balance on the invoice after this payment"""
        total_payments = sum(payment.subtotal for payment in self.invoice.payments.all())
        return self.invoice.total_amount - total_payments

    @staticmethod
    def get_monthly_revenue_for_period(user, start_date, end_date):
        """Calculate total revenue from invoice payments within a specific period.
        Args:
            user (User): The user whose payments to consider.
            start_date (datetime): Start date of the period.
            end_date (datetime): End date of the period.
        Returns:
            Decimal: Total revenue for the specified period.
        """
        return InvoicePayment.objects.filter(
            payment_date__range=(start_date, end_date),
            invoice__created_by=user
        ).aggregate(total_revenue=models.Sum('subtotal'))['total_revenue'] or 0
        
    @staticmethod
    def get_yearly_revenue_for_period(user, start_date, end_date):
        """Calculate total revenue from invoice payments within a specific period."""
        return InvoicePayment.objects.filter(
            payment_date__range=(start_date, end_date),
            invoice__created_by=user
        ).aggregate(total_revenue=models.Sum('subtotal'))['total_revenue'] or 0

    @staticmethod
    def get_total_payments_for_invoice(invoice):
        """Get total payments made for a specific invoice."""
        return InvoicePayment.objects.filter(invoice=invoice).aggregate(total_payments=models.Sum('subtotal'))['total_payments'] or 0

    @staticmethod
    def get_payments_by_method(method):
        """Get all payments made using a specific method."""
        return InvoicePayment.objects.filter(payment_method=method).order_by('-payment_date')

    class Meta:
        ordering = ['-payment_date']
        verbose_name = 'Invoice Payment'
        verbose_name_plural = 'Invoice Payments'

class DocumentDownload(models.Model):
    """
    Model for tracking document downloads.
    """
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='document_downloads')
    download_date = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="IP Address")
    
    def __str__(self):
        return f"{self.content_object} downloaded by {self.user.username} on {self.download_date}"

    class Meta:
        ordering = ['-download_date']
        verbose_name = 'Document Download'
        verbose_name_plural = 'Document Downloads'

class DocumentItem(models.Model):
    """Model for items in documents (Invoice, Quote, Receipt).
    """
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    # Item fields
    name = models.CharField(max_length=255, verbose_name="Item Name")
    description = models.CharField(max_length=255, blank=True, null=True)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

   
    def __str__(self):
        return f"{self.description} - {self.quantity} x {self.unit_price}"

    def save(self, *args, **kwargs):
        # Calculate the total amount for the item
        self.total_amount = self.quantity * self.unit_price
        super().save(*args, **kwargs)


class Fundraiser(models.Model):
    """
    Model for a fundraiser campaign.
    """
    title = models.CharField(max_length=100)
    description = models.TextField()
    goal = models.DecimalField(max_digits=12, decimal_places=2)
    start_date = models.DateField()
    end_date = models.DateField()
    created_on = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} - K{self.goal}"
