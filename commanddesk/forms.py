from django import forms
from .models import PartnerBill, Testimonial

class TestimonialForm(forms.ModelForm):
    class Meta:
        model = Testimonial
        fields = ['name', 'email', 'message', 'rating']


class BillForm(forms.ModelForm):
    class Meta:
        model = PartnerBill
        fields = ['bill_to', 'from_date', 'to_date']  # Include 'amount' for prepopulating

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].widget.attrs['readonly'] = True  # Make 'amount' read-only
