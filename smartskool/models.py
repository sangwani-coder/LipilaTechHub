from django.db import models
import random
from CommandDesk.models import BusinessEntity

UNPAID = 'unpaid'
PARTIALLY_PAID = 'partially_paid'
FULLY_PAID = 'fully_paid'
PAYMENT_STATUS_CHOICES = [
        (UNPAID, 'Unpaid'),
        (PARTIALLY_PAID, 'Partially Paid'),
        (FULLY_PAID, 'Fully Paid'),
    ]

from django.contrib.auth import get_user_model

User = get_user_model()

class SchoolMember(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="%(class)s_schools")
    school = models.ForeignKey('School', on_delete=models.CASCADE, related_name="%(class)s_schools")
    role = models.CharField(max_length=50)
    date_joined = models.DateTimeField(auto_now_add=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self.user.username} ({self.role}) - {self.school.name}"

class LoanVendor(BusinessEntity):
    VENDOR_CATEGORY = (
        ("salary_advance", "Salary Advance"),
        ("tuition", "Tuition"),
        ("payroll", "Payroll"),
        ("supplies", "Supplies"),
    )

    a_t_a_t = models.CharField(max_length=255, null=True, blank=True, verbose_name="A.T.A.T")
    min_loan_amount = models.IntegerField()
    max_loan_amount = models.IntegerField(null=True, blank=True)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2,null=True, blank=True)
    vendor_category = models.CharField(
        max_length=50, choices=VENDOR_CATEGORY, default="tuition")

    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = LoanVendor.objects.generate_unique_id()
        super().save(*args, **kwargs)

    
class Loan(models.Model):
    borrower = models.ForeignKey(User, on_delete=models.CASCADE, related_name="loans")
    lendor = models.ForeignKey(LoanVendor, on_delete=models.SET_NULL, null=True, related_name="loans")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)  # Example: 5.5% interest
    repayment_term_months = models.IntegerField()  # Term in months
    purpose = models.CharField(max_length=20, choices=[
        ("tuition", "Tuition"),
        ("payroll", "Payroll"),
        ("supplies", "Supplies"),
        ("salary_advance", "Advance"),
    ])
    authorized = models.BooleanField(default=False)
    repayment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=UNPAID,
    )
    status = models.CharField(max_length=20, choices=[
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
        ("Disbursed", "Disbursed"),
    ], default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.borrower.get_full_name()} - {self.amount} ({self.status})"
    
    @property
    def total_paid(self):
        return sum(transaction.amount for transaction in self.transactions.all())

    @property
    def repayment_status(self):
        if self.total_paid == 0:
            return "unpaid"
        elif self.total_paid < self.amount_due:
            return "partially_paid"
        elif self.total_paid >= self.amount_due:
            return "fully_paid"


class LoanRepayment(models.Model):
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name="repayments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)
    repayment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=UNPAID,
    )
    def __str__(self):
        return f"{self.loan} - {self.amount} ({self.status})"

    @property
    def total_paid(self):
        return sum(transaction.amount for transaction in self.loan.transactions.all())

    @property
    def repayment_status(self):
        if self.total_paid == 0:
            return "unpaid"
        elif self.total_paid < self.amount_due:
            return "partially_paid"
        elif self.total_paid >= self.amount_due:
            return "fully_paid"
            
# School admin models
class School(BusinessEntity):
    SCHOOL_CATEGORIES = (
        ("primary", "Primary"),
        ("secondary", "Secondary"),
        ("tertiary", "Tertiary"),
        ("vocational", "Vocational"),
        ("special_needs", "Special Needs"),
        ("combined", "Combined"),
    )
    school_category = models.CharField(
        max_length=50, choices=SCHOOL_CATEGORIES, default="primary")

    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = School.objects.generate_unique_id()
        super().save(*args, **kwargs)


class CollegeStudent(SchoolMember):
    unique_id = models.CharField(max_length=6, unique=False, editable=False, null=True, blank=True)
    sex = models.CharField(max_length=100)
    major = models.CharField(max_length=50, blank=True, null=True)
    index_number = models.CharField(max_length=50, blank=True, null=True)
    tuition_fee = models.DecimalField(max_digits=10, decimal_places=2)
    date_of_birth = models.DateField()
    classroom = models.ForeignKey('Classroom', on_delete=models.SET_NULL, null=True, blank=True, related_name="college_students")

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.unique_id})"
    
    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = self.generate_unique_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_id():
        while True:
            unique_id = f"{random.randint(100000, 999999)}"
            if not CollegeStudent.objects.filter(unique_id=unique_id).exists():
                return unique_id


class Sponsor(SchoolMember):
    sponsor_details = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} (Sponsor) - {self.school.name}"


class PrimaryStudent(models.Model):
    unique_id = models.CharField(max_length=6, unique=False, editable=False, null=True, blank=True)  # 6-digit unique ID
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    school = models.ForeignKey('School', on_delete=models.CASCADE, related_name="primary_students")
    sex = models.CharField(max_length=100)
    tuition_fee = models.DecimalField(max_digits=10, decimal_places=2)
    date_of_birth = models.DateField()
    grade = models.CharField(max_length=50, blank=True, null=True)  # e.g., "Grade 5"
    classroom = models.ForeignKey('Classroom', on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    sponsor = models.ForeignKey(
        Sponsor, on_delete=models.CASCADE, related_name="students")
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.unique_id})"
    
    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = self.generate_unique_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_id():
        while True:
            unique_id = f"{random.randint(100000, 999999)}"
            if not PrimaryStudent.objects.filter(unique_id=unique_id).exists():
                return unique_id


class Teacher(SchoolMember):
    teacher_subject = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} (Teacher) - {self.school.name}"


class Staff(SchoolMember):
    staff_position = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} (Staff) - {self.school.name}"


class Classroom(models.Model):
    school = models.ForeignKey(
        School, on_delete=models.CASCADE, related_name="classrooms")
    name = models.CharField(max_length=100)  # e.g., "Peacock"
    grade = models.CharField(max_length=50)  # e.g., "Grade 5"
    teacher = models.ForeignKey(
        Teacher, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_classrooms", limit_choices_to={"role": "teacher"}
    )
    created_at = models.DateTimeField(auto_now=True)
    tuition_fee = models.IntegerField(null=True, blank=True)
    capacity = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.name
    

class PrimaryPayment(models.Model):
    """
    Represents the total amount due for a specific fee.
    """
    payment_number = models.IntegerField(editable=False)
    payee = models.ForeignKey(PrimaryStudent, on_delete=models.SET_NULL, null=True, related_name="payments")
    amount_due = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    purpose = models.CharField(max_length=20, choices=[
        ("tuition", "Tuition"),
        ("registration", "Registration"),
        ("pta", "PTA"),
        ("uniforms", "Uniforms"),
        ("penalty", "Penalty"),
    ])
    term = models.CharField(max_length=20, choices=[
        ("one", "Term 1"),
        ("two", "Term 2"),
        ("three", "Term 3"),
        ("full", "Year"),
    ])
    description = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=UNPAID,
    )

    @property
    def total_paid(self):
        return sum(transaction.amount for transaction in self.transactions.all())

    @property
    def status(self):
        if self.total_paid == 0:
            return "unpaid"
        elif self.total_paid < self.amount_due:
            return "partially_paid"
        elif self.total_paid >= self.amount_due:
            return "fully_paid"

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.payment_number} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.payment_number:
            self.payment_number = self.generate_unique_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_id():
        while True:
            payment_id = f"{random.randint(100000, 999999)}"
            if not PrimaryPayment.objects.filter(payment_number=payment_id).exists():
                return payment_id



class CollegePayment(models.Model):
    """
    Represents the total amount due for a specific fee.
    """
    payment_number = models.IntegerField(editable=False)
    payee = models.ForeignKey(
        CollegeStudent, on_delete=models.CASCADE, related_name="payments")
    amount_due = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    purpose = models.CharField(max_length=20, choices=[
        ("tuition", "Tuition"),
        ("application", "application"),
        ("library", "Library"),
        ("penalty", "Penalty"),
        ("hostel", "Hostel"),
        ("other", "Other"),
    ])
    description = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=UNPAID,
    )

    @property
    def total_paid(self):
        return sum(transaction.amount for transaction in self.transactions.all())

    @property
    def status(self):
        if self.total_paid == 0:
            return "unpaid"
        elif self.total_paid < self.amount_due:
            return "partially_paid"
        elif self.total_paid >= self.amount_due:
            return "fully_paid"

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.payment_number} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.payment_number:
            self.payment_number = self.generate_unique_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_id():
        while True:
            payment_id = f"{random.randint(100000, 999999)}"
            if not CollegePayment.objects.filter(payment_number=payment_id).exists():
                return payment_id
            
class Announcement(models.Model):
    school = models.ForeignKey(
        School, on_delete=models.CASCADE, related_name="announcements")  # Link to school
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="announcements")

    def __str__(self):
        return self.title


class Communication(models.Model):
    sponsor = models.ForeignKey(
        School, on_delete=models.CASCADE,
        related_name="communication",
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.sponsor.user.get_full_name()})"
