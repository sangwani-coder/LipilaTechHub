from django import forms
from commanddesk.models import Businesse
from lipila.models import KYCData
from zambia_geo.utils import get_city_choices
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
User = get_user_model()

class KYCEditForm(forms.ModelForm):
    class Meta:
        model = KYCData
        fields = [
            "id_document",
            'id_number',
            "id_type",
            "address",
            "district",
            "province",
            "primary_mobile",
            "secondary_mobile",
            "digital_photo",
            'mobile_money_account_name',
            'mobile_money_number',
        ]
        widgets = {
            'address': forms.Textarea(attrs={'rows': 1}),
        }


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        # make email readonly
        widgets = {
            'email': forms.TextInput(attrs={'readonly': 'readonly'}),
        }


class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["username", "email", 'user_type', "password", "confirm_password"]

    def __init__(self, *args, **kwargs):
        self.user_type = kwargs.pop('user_type')
        super().__init__(*args, **kwargs)
        
        if self.user_type =='patron':
            # Limit user_type choices to only patron and creator
            self.fields['user_type'].choices = [
                ('creator', _('Creator')),
                ('patron', _('Patron')),
                ('guest', _('Guest')),
            ]
        elif self.user_type == 'admin':
            # Limit user_type choices to only admin
            self.fields['user_type'].choices = [
                ('admin', _('Admin')),
            ]
        else:
            # Default to all user types
            self.fields['user_type'].choices = User.USER_TYPE_CHOICES
        
        # Set initial value for user_type
        self.fields['user_type'].initial = self.user_type
        
        # Customize field labels
        self.fields['user_type'].label = _('User Role')
        self.fields['username'].label = _('Username')
        self.fields['email'].label = _('Email Address')
        
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match")


class BusinesseForm(forms.ModelForm):
    class Meta:
        model = Businesse
        fields = [
            "category",
            "name",
            'nickname',
            'tag_line',
            "address",
            "phone",
            "province",
            "district",
            "email",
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
            'address': 'Business Address',
            'phone': 'Phone Number',
            'website': 'Website',
            'logo': 'Logo',
            'tax_id_number': 'Tax ID Number',
            'pacra_registration_number': 'PACRA Registration Number',
            'nickname': 'Nickname',
        }

# create basic Business Form for signup
class BusinessSignupForm(forms.ModelForm):
    class Meta:
        model = Businesse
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
            'phone': 'Business Phone Number',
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
