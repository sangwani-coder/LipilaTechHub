from django import forms
from commanddesk.models import Business
from .models import (
    SchoolProfile,
    AcademicSession,
    Term, ClassLevel, Student, Event,
    Teacher, Fee, Subject, Pupil)
from django.contrib.auth import get_user_model

User = get_user_model()


from django import forms
from .models import Event, User

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            "title", "description", "start_date", "end_date",
            "location", "school", "attendees", "is_active"
        ]
        widgets = {
            "start_date": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "end_date": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "attendees": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop("business_profile", None)
        super().__init__(*args, **kwargs)

        if business_profile:
            self.fields["school"].queryset = self.fields["school"].queryset.filter(business=business_profile)
            self.fields["attendees"].queryset = User.objects.filter(
                business=business_profile, is_active=True
            )


class TeacherCreateForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = [
            'user', 'school', 'department', 'staff_id',
            'qualification', 'specialization',
            'date_of_employment'
        ]
        widgets = {
            'date_of_employment': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)

        if business_profile:
            # exclude users already linked to a Teacher profile
            existing_teachers = Teacher.objects.values_list(
                'user_id', flat=True)
            self.fields['user'].queryset = (
                User.objects.filter(role='teacher',
                                    business=business_profile)
                .exclude(id__in=existing_teachers)
            )
            self.fields['school'].queryset = SchoolProfile.objects.filter(
                business=business_profile)
            

class TeacherUpdateForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = [
            'user', 'school', 'department', 'staff_id',
            'qualification', 'specialization',
            'date_of_employment', 'subjects'
        ]
        widgets = {
            'date_of_employment': forms.DateInput(attrs={'type': 'date'}),
            'subjects': forms.CheckboxSelectMultiple(),  # multi-subject selection
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)

        if business_profile:
            self.fields['user'].queryset = (
                User.objects.filter(role='teacher', business=business_profile))
            self.fields['school'].queryset = SchoolProfile.objects.filter(
                business=business_profile)
            self.fields['subjects'].queryset = Subject.objects.filter(
                school__business=business_profile)


class SchoolUserCreateForm(forms.ModelForm):
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)
    class Meta:
        model = User
        fields = [
            "email",
            "password1",
            "password2",
            "first_name",
            "last_name",
            "role",
            "business",
            "date_of_birth",
            "is_active",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
        }
        labels = {
            "role": "Role",
            "business": "Select School",
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        # Restrict roles to allowed
        allowed_roles = ["admin", "teacher",
                         "guardian", "sponsor", "student"]
        self.fields["role"].choices = [
            (k, v) for k, v in User.ROLE_CHOICES if k in allowed_roles
        ]
        if business_profile:
            # Filter users by business profile
            self.fields['business'].queryset = Business.objects.filter(
                admin=business_profile.admin)

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 != password2:
            raise forms.ValidationError("Passwords do not match")
        
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class SchoolUserEditForm(forms.ModelForm):
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)
    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "role",
            "primary_phone",
            "secondary_phone",
            "address",
            "business",
            "profile_picture",
            "date_of_birth",
            "is_active",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
        }
        labels = {
            "role": "Role",
            "business": "Select Organization",
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        # Restrict roles to allowed
        allowed_roles = ["admin", "teacher",
                         "guardian", "sponsor", "student"]
        self.fields["role"].choices = [
            (k, v) for k, v in User.ROLE_CHOICES if k in allowed_roles
        ]
        if business_profile:
            # Filter users by business profile
            self.fields['business'].queryset = Business.objects.filter(
                admin=business_profile.admin)
    

class StudentCreateForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["user", "admission_number",
                  "class_level", "date_of_admission", "sponsor"]
        widgets = {
            "date_of_admission": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        if business_profile:
            existing_students = Student.objects.values_list(
                'user_id', flat=True)
            self.fields['user'].queryset = (
                User.objects.filter(role='student',
                                    business=business_profile)
                .exclude(id__in=existing_students)
            )
            self.fields['class_level'].queryset = ClassLevel.objects.filter(
                school__business=business_profile)
            self.fields['sponsor'].queryset = User.objects.filter(
                role='sponsor', business=business_profile)
            

class StudentUpdateForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["user", "admission_number",
                  "class_level", "date_of_admission", "sponsor"]
        widgets = {
            "date_of_admission": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        if business_profile:
            self.fields['user'].queryset = (
                User.objects.filter(role='student',
                                    business=business_profile)
            )
            self.fields['class_level'].queryset = ClassLevel.objects.filter(
                school__business=business_profile)
            self.fields['sponsor'].queryset = User.objects.filter(
                role='sponsor', business=business_profile)


class PupilForm(forms.ModelForm):
    class Meta:
        model = Pupil
        fields = ["first_name", 'last_name', "admission_number", "class_level", "date_of_admission", "guardian",
                  'address', 'profile_picture', 'date_of_birth', 'is_active']
        widgets = {
            "date_of_admission": forms.DateInput(attrs={"type": "date"}),
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        if business_profile:
            self.fields['class_level'].queryset = ClassLevel.objects.filter(
                school__business=business_profile)
            self.fields['guardian'].queryset = User.objects.filter(
                role='guardian', business=business_profile)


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
            self.fields['class_levels'].queryset = ClassLevel.objects.filter(
                school__business=business_profile)
            self.fields['school'].queryset = SchoolProfile.objects.filter(
                business=business_profile)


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
            self.fields['class_levels'].queryset = ClassLevel.objects.filter(
                school__business=business_profile)
            self.fields['term'].queryset = Term.objects.filter(
                session__school__business=business_profile)


class AcademicSessionForm(forms.ModelForm):
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}))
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
        self.fields['school'].queryset = SchoolProfile.objects.filter(
            business=business_profile)


class TermForm(forms.ModelForm):
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}))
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
            self.fields['session'].queryset = AcademicSession.objects.filter(
                school__business=business_profile)


class ClassLevelForm(forms.ModelForm):
    class Meta:
        model = ClassLevel
        fields = ['name', 'school', 'description',
                  'class_teacher', 'subject_teachers']

        # Add placeholders for better UX
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g., Grade 1'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Brief description of the class level'}),
            'class_teacher': forms.Select(attrs={'class': 'form-control'}),
            'subject_teachers': forms.CheckboxSelectMultiple(),  # multiple teachers selection
        }

    # Override init method to only select schools belonging to the business profile
    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)

        self.fields['school'].queryset = SchoolProfile.objects.filter(
            business=business_profile)
        self.fields['class_teacher'].queryset = User.objects.filter(
            role="teacher",
            teacher__school__business=business_profile
        )
        self.fields['subject_teachers'].queryset = User.objects.filter(
            role="teacher",
            teacher__school__business=business_profile
        )


class SchoolProfileForm(forms.ModelForm):
    established_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    is_tertiary = forms.ChoiceField(
        choices=[(True, "Yes"), (False, "No")],
        widget=forms.RadioSelect,
        label="Is Tertiary Institution?",
        initial=False
    )

    class Meta:
        model = SchoolProfile
        fields = [
            'is_tertiary', 'name', 'type', 'management_type', 'motto', 'logo',
            'address', 'city', 'country', 'postal_code',
            'primary_phone', 'secondary_phone', 'email', 'website',
            'established_date', 'about', 'currency'
        ]
        widgets = {
            'about': forms.Textarea(attrs={'rows': 4}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }

        labels = {
            'is_tertiary': 'Is Tertiary Institution?',
            'name': 'School Name',
            'type': 'School Type',
            'motto': 'Motto',
            'logo': 'Logo',
            'address': 'Address',
            'city': 'City',
            'state': 'State/Province',
            'country': 'Country',
            'postal_code': 'Postal Code',
            'email': 'Email Address',
            'website': 'Website URL',
            'established_date': 'Established Date',
            'about': 'About the School',
            'currency': 'Primary Currency',
        }
