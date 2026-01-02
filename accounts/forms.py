from django import forms
from commanddesk.models import Business
from zambia_geo.utils import get_city_choices
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
User = get_user_model()


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "role"]
        # make email readonly
        widgets = {
            'email': forms.TextInput(attrs={'readonly': 'readonly'}),
        }


class UserRegistrationForm(forms.ModelForm):
    password1 = forms.CharField(label=_("Password"), widget=forms.PasswordInput)
    password2 = forms.CharField(label=_("Confirm Password"), widget=forms.PasswordInput)
    class Meta:
        model = User
        fields = ["email", 'role', "password1", "password2"]

        widgets  = {
            'password1': forms.PasswordInput(),
            'password2': forms.PasswordInput(),
        }
        
        labels = {
            'email': _('Email Address'),
            'role': _('User Role'),
        }

    def __init__(self, *args, **kwargs):
        self.role = kwargs.pop('role')
        super().__init__(*args, **kwargs)
        
        if self.role =='patron':
            # Limit role choices to only patron and creator
            self.fields['role'].choices = [
                ('creator', _('Creator')),
                ('patron', _('Patron')),
            ]
        elif self.role == 'admin':
            # Limit role choices to only admin
            self.fields['role'].choices = [
                ('admin', _('Admin')),
            ]
        else:
            # Default to all user types
            self.fields['role'].choices = User.ROLE_CHOICES
        
        # Set initial value for role
        self.fields['role'].initial = self.role
        
        # Customize field labels
        self.fields['role'].label = _('User Role')
        self.fields['email'].label = _('Email Address')
        
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 != password2:
            raise forms.ValidationError("Passwords do not match")


# create basic Business Form for signup
class BusinessSignupForm(forms.ModelForm):
    class Meta:
        model = Business
        fields = [
            "category",
            "name",
            "address",
            "province",
            "district",
        ]

        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
        }
        labels = {
            'name': 'Legal Business Name',
            'address': 'Business Address',
            'primary_phone': 'Business Phone Number',
            'category': 'Select Business Category',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.instance and self.instance.province:
            self.fields['district'].choices = get_city_choices(self.instance.province)
    
    def clean(self):
        cleaned_data = super().clean()
        province = cleaned_data.get('province')
        city = cleaned_data.get('district')
        
        if province and city:
            valid_cities = [c[0] for c in get_city_choices(province)]
            if city not in valid_cities:
                raise forms.ValidationError({
                    'district': 'Select a valid city for the chosen province'
                })
        
        return cleaned_data

    def save(self, commit=True):
        # Check if business name already exists
        business_name = self.cleaned_data.get('name')
        if Business.objects.filter(name__iexact=business_name).exists():
            raise forms.ValidationError("A business with this name already exists.")
        return super().save(commit=commit)

class BusinessEditForm(forms.ModelForm):
    class Meta:
        model = Business
        fields = [
            "category",
            'nickname',
            'tag_line',
            "address",
            "address_2",
            "primary_phone",
            "secondary_phone",
            "province",
            "district",
            "email_address",
            'website',
            'logo',
            'tax_id_number',
            'pacra_registration_number',
            'bank_name',
            'bank_branch',
            'bank_account_name',
            'bank_account_number',
            'mobile_money_provider',
            'mobile_money_account_name',
            'mobile_money_number',
        ]

        # helper text for tag_line
        help_texts = {
            'tag_line': 'A short description of your business, e.g. "We provide quality products at affordable prices."',
            'bank_name': 'Name of your bank, e.g. "Zambia National Commercial Bank"',
            'bank_branch': 'Branch of your bank, e.g. "Lusaka Main Branch"',
            'bank_account_name': 'Name on the bank account, e.g. "Lipila Enterprises Ltd"',
            'bank_account_number': 'Your bank account number, e.g. "1234567890"',
            'mobile_money_provider': 'e.g. "MTN Mobile Money", "Airtel Money", etc.',
        }
        # make address a textarea
        widgets = {
            'address': forms.Textarea(attrs={'rows': 1}),
        }
        labels = {
            'category': 'Select Business Category',
            'name': 'Legal Business Name',
            'address': 'Physical Business Address',
            'tax_id_number': 'Tax ID Number',
            'nickname': 'Business Nickname',
        }
