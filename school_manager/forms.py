from django import forms
from .models import (
    SchoolProfile,
    AcademicSession,
    Term, ClassLevel,
    Teacher, Fee, Subject)
from django.contrib.auth import get_user_model

User = get_user_model()

class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'school', 'code', 'class_levels', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }
        # Add placeholders for better UX
        widgets.update({
            'name': forms.TextInput(attrs={'placeholder': 'e.g Science'}),
            'code': forms.TextInput(attrs={'placeholder': 'e.g SCI'}),
            'class_levels': forms.CheckboxSelectMultiple(),  # multiple classes selection
            'description': forms.Textarea(attrs={'placeholder': 'Brief description of the subject'}),
        })

    # Override init method to only select class levels and terms belonging to the business profile
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        if business_profile:
            self.fields['class_levels'].queryset = ClassLevel.objects.filter(school__owner=business_profile)
            self.fields['school'].queryset = SchoolProfile.objects.filter(owner=business_profile)

class FeeForm(forms.ModelForm):
    class Meta:
        model = Fee
        fields = ['name', 'amount', 'class_levels', 'term', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }
        # Add placeholders for better UX
        widgets.update({
            'name': forms.TextInput(attrs={'placeholder': 'e.g., Tuition Fee'}),
            'amount': forms.NumberInput(attrs={'placeholder': 'Amount in primary currency'}),
            'class_levels': forms.CheckboxSelectMultiple(),  # multiple classes selection
            'term': forms.Select(attrs={'class': 'form-control'}),
        })

    # Override init method to only select class levels and terms belonging to the business profile
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        if business_profile:
            self.fields['class_levels'].queryset = ClassLevel.objects.filter(school__owner=business_profile)
            self.fields['term'].queryset = Term.objects.filter(session__school__owner=business_profile)

class AcademicSessionForm(forms.ModelForm):
    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    is_current = forms.ChoiceField(
        choices=[(True, "Yes"), (False, "No")],
        widget=forms.RadioSelect,
        label="Is Current?",
        initial=False
    )

    class Meta:
        model = AcademicSession
        fields = ['name', 'school', 'start_date', 'end_date', 'is_current']

        # Add placeholders for better UX
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g., 2023/2024'}),
            'school': forms.Select(attrs={'class': 'form-control'}),
        }
    # Override init method to only select schools belonging to the business profile
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        self.fields['school'].queryset = SchoolProfile.objects.filter(owner=business_profile)

class TermForm(forms.ModelForm):
    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    is_current = forms.ChoiceField(
        choices=[(True, "Yes"), (False, "No")],
        widget=forms.RadioSelect,
        label="Is Current?",
        initial=False
    )

    class Meta:
        model = Term
        fields = ['name', 'session', 'start_date', 'end_date', 'is_current']

        widgets = {
            'name': forms.Select(attrs={'class': 'form-control'}),
            'session': forms.Select(attrs={'class': 'form-control'}),
        }

    # Override init method to only select sessions belonging to the business profile
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        if business_profile:
            self.fields['session'].queryset = AcademicSession.objects.filter(school__owner=business_profile)


class ClassLevelForm(forms.ModelForm):
    class Meta:
        model = ClassLevel
        fields = ['name', 'school', 'description', 'class_teacher']

    # Override init method to only select schools belonging to the business profile
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        self.fields['school'].queryset = SchoolProfile.objects.filter(owner=business_profile)
        self.fields['class_teacher'].queryset = Teacher.objects.filter(school__owner=business_profile)

    # Add placeholders for better UX
    widgets = {
        'name': forms.TextInput(attrs={'placeholder': 'e.g., Grade 1'}),
        'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Brief description of the class level'}),
        'class_teacher': forms.Select(attrs={'class': 'form-control'}),
    }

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
            'established_date', 'about', 'currency'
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
            'currency': 'Primary Currency',
        }
