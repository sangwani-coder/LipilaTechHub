from django import forms
from .models import Document, DocumentItem, Customer, PartnerBill
from commanddesk.models import Business
from django.contrib.auth import get_user_model

User = get_user_model()

class PartnerBillForm(forms.ModelForm):
    class Meta:
        model = PartnerBill
        fields = ['business', 'from_date', 'to_date']  # Include 'amount' for prepopulating

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].widget.attrs['readonly'] = True  # Make 'amount' read-only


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
           

class CustomerCreateForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = [
            'user',
        ]
       
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)

        if business_profile:
            # exclude users already linked to a Customer profile
            existing_clients = Customer.objects.values_list(
                'user_id', flat=True)
            self.fields['user'].queryset = (
                User.objects.filter(user_type='client',
                                    company=business_profile)
                .exclude(id__in=existing_clients)
            )

            
class CustomerUpdateForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = [
            'user'
        ]
      
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)

        if business_profile:
            self.fields['user'].queryset = (
                User.objects.filter(user_type='client', company=business_profile))