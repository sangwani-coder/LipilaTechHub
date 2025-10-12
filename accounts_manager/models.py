from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    USER_TYPE_CHOICES = (
        ('admin', 'Administrator'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
        ('guardian', 'Guardian'),
        ('sponsor', 'Sponsor'),
        ('staff', 'Staff'),
        ('client', 'Client / Customer'),
        ('creator', 'Creator'),
        ('patron', 'Patron'),
        ('supplier', 'Supplier'),
    )
    
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES)
    primary_phone = models.CharField(max_length=20)
    secondary_phone = models.CharField(max_length=20, null=True, blank=True)
    address = models.TextField(blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    business = models.ForeignKey(
        'commanddesk.Business', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='users'
    )

    def __str__(self):
        return f"{self.get_full_name()} ({self.user_type})"
