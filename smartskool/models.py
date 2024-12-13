from django.db import models
from django.contrib.auth.models import User
import random


class LoanVendor(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="loan_vendor")
    vendor_id = models.CharField(
        max_length=6, unique=True, editable=False)
    name = models.CharField(max_length=255)
    a_t_a_t = models.CharField(max_length=255)
    min_amount = models.IntegerField()
    max_amount = models.IntegerField()
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.vendor_id:
            self.vendor_id = self.generate_unique_vendor_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_vendor_id():
        while True:
            vendor_id = f"{random.randint(100000, 999999)}"
            if not LoanVendor.objects.filter(vendor_id=vendor_id).exists():
                return vendor_id

    def __str__(self):
        return self.name

class Loan(models.Model):
    borrower = models.ForeignKey(User, on_delete=models.CASCADE, related_name="loans")
    vendor = models.ForeignKey(LoanVendor, on_delete=models.SET_NULL, null=True, related_name="loans")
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
    status = models.CharField(max_length=20, choices=[
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
        ("Completed", "Completed"),
    ], default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.borrower.get_full_name()} - {self.amount} ({self.status})"

class LoanRepayment(models.Model):
    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name="repayments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[
        ("Pending", "Pending"),
        ("Partially_paid", "Partially_paid"),
        ("Completed", "Completed"),
    ])
    def __str__(self):
        return f"{self.loan} - {self.amount} ({self.status})"

            
# School admin models
class School(models.Model):
    school_id = models.CharField(
        max_length=6, unique=True, editable=False, blank=True)  # 6-digit unique ID
    school_name = models.CharField(max_length=255)
    school_address = models.TextField()
    school_phone = models.CharField(max_length=15)
    school_email = models.EmailField()
    # The main admin/owner of the school
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="schools", verbose_name="Administrator")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.school_name} - {self.school_id}"

    def save(self, *args, **kwargs):
        if not self.school_id:
            self.school_id = self.generate_unique_school_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_school_id():
        while True:
            school_id = f"{random.randint(100000, 999999)}"
            if not School.objects.filter(school_id=school_id).exists():
                return school_id


class SchoolTeacherSponsor(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="user_schools")
    school = models.ForeignKey(
        School, on_delete=models.CASCADE, related_name="user_schools")
    role = models.CharField(
        max_length=50,
        choices=(
            ("admin", "Admin"),
            ("teacher", "Teacher"),
            ("staff", "Staff"),
            ("sponsor", "Sponsor"),
        ),
    )
    date_joined = models.DateTimeField(auto_now_add=True)

    # Role-specific fields
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    teacher_subject = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} ({self.role}) - {self.school.school_name}"


class Classroom(models.Model):
    school = models.ForeignKey(
        School, on_delete=models.CASCADE, related_name="classrooms")
    name = models.CharField(max_length=100)  # e.g., "Peacock"
    grade = models.CharField(max_length=50)  # e.g., "Grade 5"
    teacher = models.ForeignKey(
        SchoolTeacherSponsor, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_classrooms", limit_choices_to={"role": "teacher"}
    )
    created_at = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)
    tuition_fee = models.IntegerField(null=True, blank=True)
    capacity = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.name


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


class Student(models.Model):
    student_id = models.CharField(
        max_length=6, unique=False, editable=False, null=True, blank=True)  # 6-digit unique ID
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    sex = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True)
    school = models.ForeignKey(
        School, on_delete=models.CASCADE, related_name="students")
    sponsor = models.ForeignKey(
        SchoolTeacherSponsor, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="sponsored_students", limit_choices_to={"role": "sponsor"}
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    tuition_fee = models.IntegerField(null=True, blank=True)

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return f"{self.get_full_name()} - {self.school}"

    def save(self, *args, **kwargs):
        if not self.student_id:
            self.student_id = self.generate_unique_student_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_student_id():
        while True:
            student_id = f"{random.randint(100000, 999999)}"
            if not Student.objects.filter(student_id=student_id).exists():
                return student_id


class Payment(models.Model):
    """
    Represents the total amount due for a specific fee.
    """
    UNPAID = 'unpaid'
    PARTIALLY_PAID = 'partially_paid'
    FULLY_PAID = 'fully_paid'

    PAYMENT_STATUS_CHOICES = [
        (UNPAID, 'Unpaid'),
        (PARTIALLY_PAID, 'Partially Paid'),
        (FULLY_PAID, 'Fully Paid'),
    ]
    payment_number = models.IntegerField(editable=False)
    school = models.ForeignKey(
        School, on_delete=models.SET_NULL, null=True, related_name="payments")
    student = models.ForeignKey(
        Student, on_delete=models.SET_NULL, null=True, related_name="payments")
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
            self.payment_number = self.generate_unique_payment_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_payment_id():
        while True:
            payment_id = f"{random.randint(100000, 999999)}"
            if not Payment.objects.filter(payment_number=payment_id).exists():
                return payment_id


class Transaction(models.Model):
    """
    Records individual payments made towards a Payment.
    """
    TRANSACTION_STATUS = (
        ('PENDING', 'PENDING'),
        ('SUCCESSFUL', 'SUCCESSFUL'),
        ('FAILED', 'FAILED'),
        )
    payment = models.ForeignKey(
        Payment, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    date = models.DateTimeField(auto_now_add=True)
    # e.g., Receipt or Transaction ID
    reference = models.CharField(max_length=100, editable=False)
    payer_msisdn = models.CharField(max_length=100)
    payer = models.CharField(max_length=100, null=True)
    wallet_type = models.CharField(max_length=100)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS, default='PENDING')

    def __str__(self):
        return f"{self.payment} - {self.payer}"
    
    def get_formatted_date(self):
        """
        Returns the DateTimeField formatted as 'YYYY-MM-DD', matching the regex /^\d{4}-\d{2}-\d{2}$/
        """
        if self.date:
            return self.date.strftime("%Y-%m-%d")
        return None

    def save(self, *args, **kwargs):
        if self.amount <= 20:
            raise ValueError("Transaction amount must be greater than 20.")

        super().save(*args, **kwargs)


class Communication(models.Model):
    sponsor = models.ForeignKey(
        SchoolTeacherSponsor, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="communication", limit_choices_to={"role": "sponsor"}
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.sponsor.user.get_full_name()})"
