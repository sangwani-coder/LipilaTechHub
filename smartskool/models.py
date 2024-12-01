from django.db import models
from django.contrib.auth.models import User
import random

# School admin models
class School(models.Model):
    school_id = models.CharField(max_length=6, unique=True, editable=False)  # 6-digit unique ID
    name = models.CharField(max_length=255)
    address = models.TextField()
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="schools")  # The main admin/owner of the school
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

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
    
    
class UserSchool(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_schools")
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="user_schools")
    role = models.CharField(
        max_length=50,
        choices=(
            ("admin", "Admin"),
            ("teacher", "Teacher"),
            ("staff", "Staff"),
        ),
    )
    date_joined = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.role}) - {self.school.name}"


class Teacher(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="teacher")
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="teachers")  # Link to school
    phone = models.CharField(max_length=15)
    subject = models.CharField(max_length=100)
    date_hired = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.get_full_name()


class Classroom(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="classrooms")  # Link to school
    name = models.CharField(max_length=100)  # e.g., "Peacock"
    grade = models.CharField(max_length=50)  # e.g., "Grade 5"
    teacher = models.ForeignKey(
        Teacher, on_delete=models.SET_NULL, null=True, related_name="classes")
    created_at = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)
    tuition_fee = models.IntegerField() # New addition

    def __str__(self):
        return self.name


class Announcement(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="announcements")  # Link to school
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="announcements")

    def __str__(self):
        return self.title


# Sponsor & student models
class Sponsor(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="sponsor")
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.get_full_name()

class SponsorSchool(models.Model):
    user = models.ForeignKey(Sponsor, on_delete=models.CASCADE, related_name="sponsor_schools")
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="sponsor_schools")
    role = models.CharField(
        max_length=50,
        choices=(
            ("parent", "Parent"),
            ("guardian", "Guardian"),
            ("other", "Othor"),
        ),
    )
    date_joined = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.user.username} ({self.role}) - {self.school.name}"


class Student(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100) 
    sex = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    created_at = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="students")
    sponsor = models.ForeignKey(
        Sponsor, on_delete=models.SET_NULL, null=True, related_name="students")
    classroom = models.ForeignKey(Classroom, on_delete=models.SET_NULL, null=True, related_name="students")
    
    def get_full_student_name(self):
        return self.first_name + ' ' + self.last_name

    def __str__(self):
        return self.get_full_student_name()


class Payment(models.Model):
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, related_name="payments")
    student = models.ForeignKey(
        Student, on_delete=models.SET_NULL, null=True, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[
        ("pending", "Pending"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ], default="pending")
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

    def __str__(self):
        return f"{self.student.get_full_student_name()} - {self.amount} ({self.status})"


class Communication(models.Model):
    sponsor = models.ForeignKey(
        Sponsor, on_delete=models.CASCADE, related_name="communications")
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.sponsor.user.get_full_name()})"
