from django.db import models
from django.contrib.auth.models import User


# School admin models
class Teacher(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="teacher")
    phone = models.CharField(max_length=15)
    subject = models.CharField(max_length=100)
    date_hired = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.user.get_full_name()


class Classroom(models.Model):
    name = models.CharField(max_length=100)  # e.g., "Grade 5A"
    grade = models.CharField(max_length=50)  # e.g., "Grade 5"
    teacher = models.ForeignKey(
        Teacher, on_delete=models.SET_NULL, null=True, related_name="classes")

    def __str__(self):
        return self.name


class Announcement(models.Model):
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="announcements")

    def __str__(self):
        return self.title
# Parent & student models


class Parent(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="parent")
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.user.get_full_name()


class Student(models.Model):
    parent = models.ForeignKey(
        Parent, on_delete=models.CASCADE, related_name="students")
    name = models.CharField(max_length=100)
    grade = models.CharField(max_length=20)
    # Stores progress-related data (e.g., scores)
    progress = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return self.name


class Payment(models.Model):
    parent = models.ForeignKey(
        Parent, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[
        ("Pending", "Pending"),
        ("Completed", "Completed"),
        ("Failed", "Failed"),
    ])
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.parent.user.get_full_name()} - {self.amount} ({self.status})"


class Communication(models.Model):
    parent = models.ForeignKey(
        Parent, on_delete=models.CASCADE, related_name="communications")
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.parent.user.get_full_name()})"
