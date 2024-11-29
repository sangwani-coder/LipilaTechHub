from django.db import models
from django.contrib.auth.models import User


class Parent(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="parent")
    phone = models.CharField(max_length=15)
    address = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.user.get_full_name()


class Student(models.Model):
    parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name="students")
    name = models.CharField(max_length=100)
    grade = models.CharField(max_length=20)
    progress = models.JSONField(default=dict, blank=True)  # Stores progress-related data (e.g., scores)

    def __str__(self):
        return self.name


class Payment(models.Model):
    parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name="payments")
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
    parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name="communications")
    title = models.CharField(max_length=255)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.parent.user.get_full_name()})"
