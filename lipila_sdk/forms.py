from django import forms
from .models import AppRegistration

class AppRegistrationForm(forms.ModelForm):
    class Meta:
        model = AppRegistration
        fields = ['name']