from django import forms
from .models import Bill, Invoice, InvoiceItem, Quote, Customer

class BillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ['owner', 'bill_to', 'from_date', 'to_date']  # Include 'amount' for prepopulating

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
            'tax_calc_type',
            'tax',
        ]
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
            'tax_calc_type': forms.Select(choices=Invoice.TAX_CALCULATION_CHOICES)
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize the discount field queryset if needed
        self.fields["discount"].queryset = Discount.objects.all()


class QuoteForm(forms.ModelForm):
    class Meta:
        model = Quote
        fields = [
            'name', 
            'description', 
            'due_date',
            'tax_calc_type',
            'tax',
        ]
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
            'tax_calc_type': forms.Select(choices=Invoice.TAX_CALCULATION_CHOICES)
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize the discount field queryset if needed
        self.fields["discount"].queryset = Discount.objects.all()
        

class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email', 'phone', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }