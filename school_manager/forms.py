from django import forms
from .models import SchoolProfile

class SchoolProfileForm(forms.ModelForm):
    established_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    class Meta:
        model = SchoolProfile
        fields = [
            'name', 'type', 'management_type', 'motto', 'logo', 'address', 'city', 'state',
            'country', 'postal_code', 'phone', 'email', 'website',
            'established_date', 'about'
        ]
        widgets = {
            'about': forms.Textarea(attrs={'rows': 4}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }
        
        labels = {
            'name': 'School Name',
            'type': 'School Type',
            'motto': 'Motto',
            'logo': 'Logo',
            'address': 'Address',
            'city': 'City',
            'state': 'State/Province',
            'country': 'Country',
            'postal_code': 'Postal Code',
            'phone': 'Phone Number',
            'email': 'Email Address',
            'website': 'Website URL',
            'established_date': 'Established Date',
            'about': 'About the School',
        }
