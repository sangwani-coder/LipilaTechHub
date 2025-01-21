from django import forms
from .models import Bill, Invoice

class BillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ['owner', 'discount', 'amount']  # Include 'amount' for prepopulating

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].widget.attrs['readonly'] = True  # Make 'amount' read-only


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ['name', 'due_date', 'amount', 'currency', 'description']

        widgets = {
            'due_date': forms.DateTimeInput(attrs={
                    'type': 'datetime-local' #This HTML5 input type provides a datetime picker
            }),
            'description': forms.Textarea(attrs={
                'rows': 3
            })
        }