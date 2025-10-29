from django import forms
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db.models import Count
from commanddesk.models import Business
from .models import ( AcademicSession, Term, ClassLevel, Event,
    Teacher, Fee, Subject, Pupil)
from .models import GuardianProfile, GuardianAssignment, Student, SchoolProfile

User = get_user_model()


# forms.py
from django import forms
from django.core.exceptions import ValidationError
from .models import GuardianProfile, GuardianAssignment, Pupil

class GuardianAssignForm(forms.Form):
    guardian_code = forms.CharField(
        max_length=50,
        label="Guardian Code",
        help_text="Enter the unique code of an existing guardian",
        widget=forms.TextInput(attrs={"placeholder": "e.g. 123456", "class": "form-control"}),
    )
    pupil = forms.ModelChoiceField(
        queryset=Pupil.objects.none(),
        required=False,
        label="Optional: Select Pupil",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    relationship = forms.CharField(
        max_length=50,
        required=False,
        label="Relationship (optional)",
        widget=forms.TextInput(attrs={"placeholder": "Father, Mother, etc.", "class": "form-control"}),
    )

    def __init__(self, *args, **kwargs):
        self.school = kwargs.pop("school")
        super().__init__(*args, **kwargs)
        # Limit pupil choices to current school
        self.fields["pupil"].queryset = Pupil.objects.filter(class_level__school=self.school)

    def clean_guardian_code(self):
        code = self.cleaned_data["guardian_code"].strip()
        try:
            self.guardian_profile = GuardianProfile.objects.get(unique_code=code)
        except GuardianProfile.DoesNotExist:
            raise ValidationError("No guardian found with this code.")
        return code

    def clean(self):
        cleaned_data = super().clean()
        pupil = cleaned_data.get("pupil")

        exists = GuardianAssignment.objects.filter(
            guardian=self.guardian_profile,
            school=self.school,
            student=pupil,
        ).exists()
        if exists:
            raise ValidationError("This guardian is already assigned to this school/pupil.")
        return cleaned_data

    def save(self):
        pupil = self.cleaned_data.get("pupil")
        relationship = self.cleaned_data.get("relationship")
        assignment, created = GuardianAssignment.objects.get_or_create(
            guardian=self.guardian_profile,
            school=self.school,
            student=pupil,
            defaults={"relationship": relationship},
        )
        return assignment


class GuardianUserForm(forms.ModelForm):
    """
    Form for school admins to create new guardian users.
    Automatically sets role to 'guardian'.
    """
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "Confirm Password", "class": "form-control"}),
        label="Confirm Password",
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "primary_phone", "password"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "First Name"}),
            "last_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Last Name"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "Email"}),
            "primary_phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone Number"}),
            "password": forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Password"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm = cleaned_data.get("confirm_password")
        if password and confirm and password != confirm:
            raise ValidationError("Passwords do not match.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "guardian"
        user.username = self.cleaned_data["email"]
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user

class GuardianAssignmentForm(forms.ModelForm):
    class Meta:
        model = GuardianAssignment
        fields = ['guardian', 'relationship']
        widgets = {
            'relationship': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Father, Mother'}),
            'guardian': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.pupil = kwargs.pop("pupil", None)
        self.school = kwargs.pop("school", None)
        super().__init__(*args, **kwargs)
        self.fields['guardian'].queryset = GuardianProfile.objects.filter(
            assignments__school=self.school
        )
        self.fields["guardian"].label_from_instance = (
                lambda obj: f"{obj.user.get_full_name()} ({obj.unique_code})"
            )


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
            'user', 'school', 'department',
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
            'staff_id': forms.TextInput(attrs={'readonly': 'readonly'}),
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
        self.business_profile = kwargs.pop('business_profile', None)
        super().__init__(*args, **kwargs)
        # Restrict roles to allowed
        allowed_roles = ["admin", "teacher",
                         "guardian", "sponsor", "student"]
        self.fields["role"].choices = [
            (k, v) for k, v in User.ROLE_CHOICES if k in allowed_roles
        ]
        if self.business_profile:
            # Filter users by business profile
            self.fields['business'].queryset = Business.objects.filter(
                admin=self.business_profile.admin)

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 != password2:
            raise forms.ValidationError("Passwords do not match")
        
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        # Create profile based role
        if self.business_profile:
            school = SchoolProfile.objects.filter(
                business=self.business_profile).first()
            if user.role == "teacher":
                teacher =  Teacher(user=user, school=school)
                teacher.save()
        if commit:
            user.business = self.business_profile
            user.save()
        return user


class SchoolUserEditForm(forms.ModelForm):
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
            'address': forms.Textarea(attrs={'rows': 2}),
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
        fields = ["first_name", 'last_name', "class_level",
                  "date_of_admission", 'address','gender',
                  'profile_picture', 'date_of_birth', 'is_active']
        widgets = {
            "date_of_admission": forms.DateInput(attrs={"type": "date"}),
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "address": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop('business_profile', None)
        self.school_profile = kwargs.pop('school_profile', None)
        super().__init__(*args, **kwargs)
        if business_profile:
            self.fields['class_level'].queryset = ClassLevel.objects.filter(
                school__business=business_profile)
                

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
    existing_fee = forms.ModelChoiceField(
        queryset=Fee.objects.none(),  # populated dynamically
        required=False,
        label="Select an existing fee (optional)",
        help_text="Choose an already created fee to link, or leave blank to create a new one.",
    )

    class Meta:
        model = Fee
        fields = ['existing_fee', 'name', 'amount', 'class_levels', 'term', 'description']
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
        single_class = kwargs.pop('single_class', False)
        super().__init__(*args, **kwargs)
        if business_profile:
            # Fees belonging to same school but not linked to any class level
            self.fields['existing_fee'].queryset = Fee.objects.filter(
                class_levels__school__business=business_profile,
                class_levels__isnull=True
            ).distinct()
            self.fields['class_levels'].queryset = ClassLevel.objects.filter(
                school__business=business_profile)
            self.fields['term'].queryset = Term.objects.filter(
                session__school__business=business_profile)
            
    # If class is already known, hide/remove the field
        if single_class and 'class_levels' in self.fields:
            self.fields.pop('class_levels')

        if not single_class and 'existing_fee' in self.fields:
            self.fields.pop('existing_fee')

        if not single_class and 'class_levels' in self.fields:
            self.fields.pop('class_levels')


class FeeAssignForm(forms.Form):
    fees = forms.ModelMultipleChoiceField(
        queryset=Fee.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label="Select Fees to Assign",
    )
    class_levels = forms.ModelMultipleChoiceField(
        queryset=ClassLevel.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label="Select Class Levels",
    )

    def __init__(self, *args, **kwargs):
        business_profile = kwargs.pop("business_profile", None)
        super().__init__(*args, **kwargs)
        if business_profile:
            self.fields["fees"].queryset = (
                Fee.objects.filter(term__session__school__business=business_profile)
                .annotate(num_classes=Count("class_levels"))
                .filter(num_classes=0)
            )
            self.fields["class_levels"].queryset = ClassLevel.objects.filter(
                school__business=business_profile
            )


class FeeEditForm(forms.ModelForm):
    """
    Update a Fee, class_level removal/addition included
    """
    class Meta:
        model = Fee
        fields = ['name', 'amount', 'class_levels', 'term', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'class_levels': forms.CheckboxSelectMultiple(),  # multiple classes selection
        }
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
        fields = ['name', 'school', 'capacity', 'description',
                  'class_teacher', 'subject_teachers']

        # Add placeholders for better UX
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g., Grade 1'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Brief description of the class level'}),
            'class_teacher': forms.Select(attrs={'class': 'form-control'}),
            'subject_teachers': forms.CheckboxSelectMultiple(),  # multiple teachers selection
            'capacity': forms.NumberInput(attrs={'placeholder': 'Maximum number of students'}),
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
