from django import forms
from .models import (
    Investor, Investment, StockItem, Payout, StockMovement,
    ProfitCalculation)
from django.contrib.auth import get_user_model
User = get_user_model()

class InvestorRegistrationForm(forms.ModelForm):
    class Meta:
        model = Investor
        fields = ['phone', 'preferred_payment_method']
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'preferred_payment_method': forms.Select(attrs={'class': 'form-control'}),
        }


class ChangeUserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }

class InvestorUpdateForm(forms.ModelForm):
    class Meta:
        model = Investor
        fields = ['phone', 'preferred_payment_method', 'balance']
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'preferred_payment_method': forms.Select(attrs={'class': 'form-control'}),
            'balance': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if not user.is_superuser:
            self.fields['balance'].disabled = True

            
class StockItemForm(forms.ModelForm):
    class Meta:
        model = StockItem
        fields = '__all__'
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'supplier': forms.TextInput(attrs={'class': 'form-control'}),
            'cost_price': forms.NumberInput(attrs={'class': 'form-control'}),
            'selling_price': forms.NumberInput(attrs={'class': 'form-control'}),
            'profit_percentage': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class InvestmentForm(forms.ModelForm):
    stock = forms.ModelChoiceField(
        queryset=StockItem.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = Investment
        fields = ['stock', 'quantity']
        widgets = {
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'value': 1
            }),
        }

class PayoutForm(forms.ModelForm):
    class Meta:
        model = Payout
        fields = ['investment', 'period_start', 'period_end', 'amount', 'payment_method', 'notes']
        widgets = {
            'investment': forms.Select(attrs={'class': 'form-control'}),
            'period_start': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'period_end': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control'}),
            'payment_method': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class StockMovementForm(forms.ModelForm):
    class Meta:
        model = StockMovement
        fields = ['stock', 'quantity', 'movement_type', 'reference']
        widgets = {
            'stock': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control'}),
            'movement_type': forms.Select(attrs={'class': 'form-control'}),
            'reference': forms.TextInput(attrs={'class': 'form-control'}),
        }

class ProfitCalculationForm(forms.ModelForm):
    class Meta:
        model = ProfitCalculation
        fields = ['period_start', 'period_end']
        widgets = {
            'period_start': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'period_end': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }