from django import forms
from .models import Document, DocumentItem, Customer


class DocumentItemForm(forms.ModelForm):
    class Meta:
        model = DocumentItem
        fields = ['name', 'quantity', 'unit_price', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            'description', 
            'due_date',
            'tax_calc_type',
            'tax',
        ]
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
            'tax_calc_type': forms.Select(choices=Document.TAX_CALCULATION_CHOICES)
        }
           


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email', 'phone', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }