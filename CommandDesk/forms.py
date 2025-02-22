from django import forms
from .models import Bill, Invoice, InvoiceItem, Quote, Customer

class BillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ['owner', 'discount', 'amount']  # Include 'amount' for prepopulating

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].widget.attrs['readonly'] = True  # Make 'amount' read-only

class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ['name', 'quantity', 'unit_price', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = [
            'name', 
            'description', 
            'due_date', 
        ]
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class QuoteForm(forms.ModelForm):
    class Meta:
        model = Quote
        fields = [
            'name', 
            'description', 
            'due_date', 
        ]
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
        

class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email', 'phone', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }