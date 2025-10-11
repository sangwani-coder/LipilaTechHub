from django.contrib.auth import get_user_model
from django import forms
from .models import Collection

User = get_user_model()

class CollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ['wallet_type', 'payer', 'amount', 'reference']
        widgets = {
            'wallet_type': forms.Select(attrs={'class': 'form-select'}),
            'payer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0967223344'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control'}),
            'reference': forms.TextInput(attrs={'class': 'form-control'}),
        }
