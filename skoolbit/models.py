import random
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.contrib.auth import get_user_model
from zambia_geo.utils import get_city_choices
from commanddesk.models import Business
User = get_user_model()


class SchoolProfile(models.Model):
    CURRENCY_CHOICES = (
        ('ZMW', 'Zambian Kwacha'),
        ('USD', 'US Dollar'),
        ('Mixed', 'US Dollar / Zambian Kwacha'),
    )
    SCHOOL_TYPE_CHOICES = (
        ('combined', 'Combined School'),
        ('daycare', 'Day Care'),
        ('preschool', 'Pre-School'),
        ('primary', 'Primary School'),
        ('secondary', 'Secondary School'),
        ('high', 'High School'),
        ('tuition', 'Tuition Center'),
        ('academy', 'Academy'),
        ('college', 'College'),
        ('university', 'University'),
        ('technical', 'Technical/Vocational School'),
        ('vocational', 'Vocational School'),
        ('special', 'Special Education'),
    )
    SCHOOL_MANAGEMENT_CHOICES = (
        ('private', 'Private'),
        ('public', 'Public'),
        ('community', 'Community'),
        ('faith_based', 'Faith-Based'),
        ('trust', 'Trust'),
        ('international', 'International'),
    )
    business = models.ForeignKey(
        Business, on_delete=models.CASCADE, related_name='schools')
    name = models.CharField(max_length=200, verbose_name="School Name")
    type = models.CharField(
        max_length=20, choices=SCHOOL_TYPE_CHOICES, verbose_name="School  Type")
    management_type = models.CharField(
        max_length=20, choices=SCHOOL_MANAGEMENT_CHOICES, default='private')
    motto = models.CharField(max_length=200, blank=True, null=True)
    logo = models.ImageField(upload_to='school_logos/', blank=True, null=True)
    address = models.TextField()
    city = models.CharField(max_length=50, choices=get_city_choices())
    country = models.CharField(max_length=100, default='Zambia')
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    primary_phone = models.CharField(max_length=20)
    secondary_phone = models.CharField(max_length=20, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    website = models.URLField(blank=True, null=True)
    established_date = models.DateField(blank=True, null=True)
    about = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_tertiary = models.BooleanField(
        default=False, help_text="Check if this is a tertiary institution.")
    currency = models.CharField(
        max_length=10, choices=CURRENCY_CHOICES, default='ZMW', verbose_name='School Currency')

    def __str__(self):
        return f"{self.name}"


class AcademicSession(models.Model):
    name = models.CharField(max_length=100)  # e.g., 2023/2024
    school = models.ForeignKey(SchoolProfile, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Ensure only one session is current per school
        if self.is_current:
            AcademicSession.objects.filter(
                school=self.school, is_current=True
            ).exclude(pk=self.pk).update(is_current=False)
        super().save(*args, **kwargs)


class Term(models.Model):
    TERM_CHOICES = (
        ('first', 'Term 1'),
        ('second', 'Term 2'),
        ('third', 'Term 3'),
    )

    name = models.CharField(max_length=10, choices=TERM_CHOICES)
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.get_name_display()} - {self.session.name}"

    def save(self, *args, **kwargs):
        # Ensure only one term is current per session
        if self.is_current:
            Term.objects.filter(
                session=self.session, is_current=True
            ).exclude(pk=self.pk).update(is_current=False)
        super().save(*args, **kwargs)


class ClassLevel(models.Model):
    name = models.CharField(max_length=100)  # e.g., Primary 1, JSS1, etc.
    school = models.ForeignKey(SchoolProfile, on_delete=models.CASCADE)
    capacity = models.PositiveIntegerField(default=40)
    description = models.TextField(blank=True, null=True)
    class_teacher = models.ForeignKey(
        User, on_delete=models.SET_NULL, blank=True, null=True, limit_choices_to={'role': 'teacher'})
    subject_teachers = models.ManyToManyField(
        User, blank=True, related_name='class_levels', limit_choices_to={'role': 'teacher'})

    def __str__(self):
        return f"{self.name}"


class Fee(models.Model):
    name = models.CharField(max_length=100)  # e.g., Tuition Fee, Exam Fee
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    class_levels = models.ManyToManyField(ClassLevel, related_name='fees')
    term = models.ForeignKey(
        Term, on_delete=models.CASCADE, related_name='fees')
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} - {self.amount}"

    class Meta:
        unique_together = ('name', 'term')


class Subject(models.Model):
    name = models.CharField(max_length=100)
    school = models.ForeignKey(SchoolProfile, on_delete=models.CASCADE)
    code = models.CharField(max_length=20, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    class_levels = models.ManyToManyField(ClassLevel, related_name='subjects')

    def __str__(self):
        return f"{self.name} ({self.school.name})"

    # Override save method to ensure unique subject names per school
    # and code names
    def save(self, *args, **kwargs):
        if not self.code:
            self.code = self.name[:3].upper()
        # Ensure unique subject names per school
        if Subject.objects.filter(name=self.name, school=self.school).exclude(pk=self.pk).exists():
            raise ValueError(
                "Subject with this name already exists in this school.")
        if Subject.objects.filter(code=self.code, school=self.school).exclude(pk=self.pk).exists():
            raise ValueError(
                "Subject with this code already exists in this school.")
        super().save(*args, **kwargs)


class Student(models.Model):
    """
    Model representing a student in the tertially education school.
    can login into the portal.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                primary_key=True, limit_choices_to={'role': 'student'})
    admission_number = models.CharField(max_length=50, unique=True)
    class_level = models.ForeignKey(
        ClassLevel, on_delete=models.SET_NULL, null=True, blank=True)
    date_of_admission = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=(
        ('male', 'Male'),
        ('female', 'Female'),
    ), blank=True, null=True)
    sponsor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='beneficiaries', limit_choices_to={'role': 'sponsor'})

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.admission_number}"


class Pupil(models.Model):
    """
    Model representing a pupil in the primary school.
    Needs no login into the portal.
    """
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    admission_number = models.CharField(max_length=50, unique=True, help_text="Auto Created on saves")
    class_level = models.ForeignKey(
        ClassLevel, on_delete=models.SET_NULL, null=True, blank=True)
    date_of_admission = models.DateField(blank=True, null=True)
    guardian = models.ForeignKey("GuardianAssignment", on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='wards')
    address = models.TextField(blank=True, null=True)
    gender = models.CharField(max_length=10, choices=(
        ('male', 'Male'),
        ('female', 'Female'),
    ), blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='profile_pics/', blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Pupil"
        verbose_name_plural = "Pupils"

    def __str__(self):
        return f"Pupil: {self.first_name} {self.last_name} - {self.admission_number}"

    @property
    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'
    
    def generate_admission_number(self):
        """
        Generates a unique admission number.
        """
        while True:
            admission_number = f"P{random.randint(100000, 999999)}"
            if not Pupil.objects.filter(admission_number=admission_number).exists():
                return admission_number
    
    def save(self, *args, **kwargs):
        if not self.admission_number:
            self.admission_number = self.generate_admission_number()
        super().save(*args, **kwargs)
      


class GuardianProfile(models.Model):
    """System-wide guardian profile linked to a single User."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True,
                                limit_choices_to={'role': 'guardian'})
    # common fields for the guardian (contact details, etc.)
    unique_code = models.CharField(max_length=50, blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True, blank=True, null=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.email
    
    def generate_unique_code(self):
        """
        Generates a unique code for the guardian specific to a school.
        """
        while True:
            unique_code = f"{random.randint(100000, 999999)}"
            if not GuardianProfile.objects.filter(unique_code=unique_code).exists():
                return unique_code
            
    def save(self, *args, **kwargs):
        if not self.unique_code:
            self.unique_code = self.generate_unique_code()
        super().save(*args, **kwargs)


class GuardianAssignment(models.Model):
    """
    Links a GuardianProfile to a Student (and optionally School).
    Allows the same guardian to be assigned to students across different schools
    and stores per-assignment metadata.
    """
    guardian = models.ForeignKey(GuardianProfile, on_delete=models.CASCADE, related_name='assignments')
    student = models.ForeignKey('Pupil', on_delete=models.CASCADE, related_name='guardian_assignments', null=True, blank=True)
    school = models.ForeignKey('SchoolProfile', on_delete=models.CASCADE, null=True, blank=True)
    relationship = models.CharField(max_length=50, blank=True, null=True)  # e.g., father, mother
    unique_code = models.CharField(max_length=50, blank=True, null=True)  # per-school codes
    date_added = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('guardian', 'student')

    def __str__(self):
        return f"{self.guardian}"

    def generate_admission_number(self):
        """
        Generates a unique admission number.
        """
        while True:
            admission_number = f"P{random.randint(100000, 999999)}"
            if not Pupil.objects.filter(admission_number=admission_number).exists():
                return admission_number
    
    def save(self, *args, **kwargs):
        if not self.unique_code:
            self.unique_code = f"{self.id}-{self.generate_admission_number()}"
        super().save(*args, **kwargs)


class Teacher(models.Model):
    TEACHER_QUALIFICATION_CHOICES = (
        ('diploma', 'Diploma'),
        ('bachelor', 'Bachelor\'s Degree'),
        ('master', 'Master\'s Degree'),
        ('phd', 'PhD/Doctorate'),
        ('other', 'Other'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE,
                                primary_key=True, limit_choices_to={'role': 'teacher'})
    school = models.ForeignKey(
        SchoolProfile, on_delete=models.SET_NULL, null=True, blank=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    staff_id = models.CharField(max_length=50, unique=True)
    qualification = models.CharField(
        max_length=20, choices=TEACHER_QUALIFICATION_CHOICES, blank=True, null=True)
    specialization = models.CharField(max_length=100, blank=True, null=True)
    date_of_employment = models.DateField(null=True, blank=True)
    subjects = models.ManyToManyField(Subject, related_name='teachers', blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.staff_id}"
    
    def generate_staff_code(self):
        """
        Generates a unique code for the guardian specific to a school.
        """
        while True:
            staff_id= f"{random.randint(100000, 999999)}"
            if not self.model.objects.filter(staff_id=staff_id).exists():
                return staff_id


class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=(
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
    ))
    remark = models.CharField(max_length=100, blank=True, null=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        unique_together = ('student', 'date')

    def __str__(self):
        return f"{self.student} - {self.date} - {self.status}"


class Result(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    term = models.ForeignKey(Term, on_delete=models.CASCADE)
    test_score = models.DecimalField(max_digits=5, decimal_places=2, validators=[
                                     MinValueValidator(0), MaxValueValidator(100)])
    exam_score = models.DecimalField(max_digits=5, decimal_places=2, validators=[
                                     MinValueValidator(0), MaxValueValidator(100)])
    total_score = models.DecimalField(max_digits=5, decimal_places=2, validators=[
                                      MinValueValidator(0), MaxValueValidator(100)])
    grade = models.CharField(max_length=2, blank=True, null=True)
    remark = models.CharField(max_length=100, blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'subject', 'term')

    def __str__(self):
        return f"{self.student} - {self.subject} - {self.total_score}"


class Payment(models.Model):
    PAYMENT_TYPE_CHOICES = (
        ('tuition', 'Tuition Fee'),
        ('uniform', 'Uniform Fee'),
        ('book', 'Book Fee'),
        ('other', 'Other Fee'),
    )

    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('partially_paid', 'Partially Paid'),
        ('cancelled', 'Cancelled'),
    )

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    payment_type = models.CharField(
        max_length=20, choices=PAYMENT_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    term = models.ForeignKey(
        Term, on_delete=models.CASCADE, related_name='payments')
    amount_paid = models.DecimalField(
        max_digits=10, decimal_places=2, default=0)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    due_date = models.DateField()
    date_paid = models.DateField(blank=True, null=True)
    receipt_number = models.CharField(max_length=50, blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.student} - {self.get_payment_type_display()} - {self.amount}"


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    location = models.CharField(max_length=200, blank=True, null=True)
    school = models.ForeignKey(SchoolProfile, on_delete=models.CASCADE)
    attendees = models.ManyToManyField(User, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} - {self.start_date.strftime('%Y-%m-%d')}"


class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    school = models.ForeignKey(SchoolProfile, on_delete=models.CASCADE)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    date_posted = models.DateTimeField(auto_now_add=True)
    target_audience = models.CharField(max_length=20, choices=(
        ('all', 'All'),
        ('teachers', 'Teachers Only'),
        ('students', 'Students Only'),
        ('parents', 'Parents Only'),
        ('staff', 'Staff Only'),
    ))
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} - {self.author}"
