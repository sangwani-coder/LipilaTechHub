from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Employee(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=100) # Job Title
    system_role = models.CharField(max_length=20, choices=[('admin', 'Admin'), ('viewer', 'Viewer')])
    date_added = models.DateTimeField(auto_now_add=True)

class Customer(models.Model):
    name = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    email = models.EmailField()
    status = models.CharField(max_length=20, default='lead')

class Application(models.Model):
    # Assuming ApplicationFormData contains these fields
    applicant_name = models.CharField(max_length=255) 
    status = models.CharField(max_length=20, default='pending')
    date_submitted = models.DateTimeField(auto_now_add=True)

class ContactMessage(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField()
    message = models.TextField()
    status = models.CharField(max_length=20, default='new')
    date_sent = models.DateTimeField(auto_now_add=True)