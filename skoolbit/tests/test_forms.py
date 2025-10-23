from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model

from commanddesk.models import Business
from skoolbit.models import (
    GuardianProfile, GuardianAssignment, Pupil,
    SchoolProfile, ClassLevel, Term, Teacher,
    AcademicSession
)
from skoolbit.forms import (
    GuardianProfileForm, GuardianAssignmentForm, EventForm,
    TeacherCreateForm, SchoolUserCreateForm,
    SubjectForm, FeeForm, AcademicSessionForm,
    TermForm
)

User = get_user_model()


class BaseFormTestCase(TestCase):
    def setUp(self):
        self.business = Business.objects.create(name="EduTech", admin_id=1)
        self.school = SchoolProfile.objects.create(name="Springfield High", business=self.business)
        self.teacher_user = User.objects.create_user(
            email="teacher@example.com", password="pass1234",
            role="teacher", business=self.business
        )
        self.student_user = User.objects.create_user(
            email="student@example.com", password="pass1234",
            role="student", business=self.business
        )
        self.guardian_user = User.objects.create_user(
            email="guardian@example.com", password="pass1234",
            role="guardian", business=self.business
        )


# -------------------------------
# GuardianProfileForm
# -------------------------------
class GuardianProfileFormTest(BaseFormTestCase):
    def test_valid_guardian_profile_form(self):
        form = GuardianProfileForm(data={
            "user": self.guardian_user.id,
            "unique_code": "G123"
        })
        self.assertTrue(form.is_valid())

    def test_user_queryset_filters_guardians_only(self):
        form = GuardianProfileForm()
        self.assertIn(self.guardian_user, form.fields["user"].queryset)
        self.assertNotIn(self.teacher_user, form.fields["user"].queryset)


# -------------------------------
# GuardianAssignmentForm
# -------------------------------
class GuardianAssignmentFormTest(BaseFormTestCase):
    def setUp(self):
        super().setUp()
        self.guardian_profile = GuardianProfile.objects.create(user=self.guardian_user)
        self.student = Pupil.objects.create(first_name='Mule', last_name='Doe')

    def test_valid_assignment_form(self):
        form = GuardianAssignmentForm(data={
            "guardian": self.guardian_profile,
            "student": self.student.id,
            "relationship": "Mother"
        })
        self.assertTrue(form.is_valid())

    def test_duplicate_guardian_student_pair_raises_validation_error(self):
        GuardianAssignment.objects.create(guardian=self.guardian_profile, student=self.student)
        form = GuardianAssignmentForm(data={
            "guardian": self.guardian_profile,
            "student": self.student.id
        })
        self.assertFalse(form.is_valid())
        self.assertIn("guardian", form.errors.__str__())


# -------------------------------
# SchoolUserCreateForm
# -------------------------------
class SchoolUserCreateFormTest(BaseFormTestCase):
    def setUp(self):
        super().setUp()
        SchoolProfile.objects.create(
            name="Hillside Academy", business=self.business
        )

    def test_password_mismatch(self):
        form = SchoolUserCreateForm(data={
            "email": "new@example.com",
            "password1": "abc123",
            "password2": "xyz456",
            "first_name": "John",
            "last_name": "Doe",
            "role": "teacher",
            "business": self.business.id,
        })
        self.assertFalse(form.is_valid())
        self.assertIn("Passwords do not match", form.errors["__all__"])

    def test_passwords_match_and_user_saved(self):
        form = SchoolUserCreateForm(data={
            "email": "newteacher@example.com",
            "password1": "pass1234",
            "password2": "pass1234",
            "first_name": "John",
            "last_name": "Doe",
            "role": "teacher",
            "business": self.business.id,
        })
        form.business_profile = self.business
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertTrue(user.check_password("pass1234"))
        # Check that a teacher profile was created
        self.assertEqual(Teacher.objects.count(), 1)


# -------------------------------
# TeacherCreateForm
# -------------------------------
class TeacherCreateFormTest(BaseFormTestCase):
    def test_queryset_filters_by_business_profile(self):
        form = TeacherCreateForm(business_profile=self.business)
        self.assertIn(self.teacher_user, form.fields["user"].queryset)


# -------------------------------
# EventForm
# -------------------------------
class EventFormTest(BaseFormTestCase):
    def test_queryset_filters_attendees_by_business(self):
        other_business = Business.objects.create(name="OtherBiz", admin_id=2)
        other_user = User.objects.create_user(
            email="outside@example.com", password="pass123",
            role="teacher", business=other_business
        )
        form = EventForm(business_profile=self.business)
        self.assertIn(self.teacher_user, form.fields["attendees"].queryset)
        self.assertNotIn(other_user, form.fields["attendees"].queryset)


# -------------------------------
# SubjectForm
# -------------------------------
class SubjectFormTest(BaseFormTestCase):
    def test_queryset_filtered_by_business_profile(self):
        class_level = ClassLevel.objects.create(name="Grade 1", school=self.school)
        form = SubjectForm(business_profile=self.business)
        self.assertIn(class_level, form.fields["class_levels"].queryset)


# -------------------------------
# AcademicSessionForm
# -------------------------------
class AcademicSessionFormTest(BaseFormTestCase):
    def test_school_queryset_filtered_by_business(self):
        form = AcademicSessionForm(business_profile=self.business)
        self.assertIn(self.school, form.fields["school"].queryset)


# -------------------------------
# TermForm
# -------------------------------
class TermFormTest(BaseFormTestCase):
    def setUp(self):
        super().setUp()
        self.session = AcademicSession.objects.create(
            name="2024/2025", school=self.school,
            start_date=timezone.now(), end_date=timezone.now()
        )

    def test_session_queryset_filtered_by_business(self):
        form = TermForm(business_profile=self.business)
        self.assertIn(self.session, form.fields["session"].queryset)


# -------------------------------
# FeeForm
# -------------------------------
class FeeFormTest(BaseFormTestCase):
    def setUp(self):
        super().setUp()
        self.class_level = ClassLevel.objects.create(name="Grade 2", school=self.school)
        self.session = AcademicSession.objects.create(
            name="2024/2025", school=self.school,
            start_date=timezone.now(), end_date=timezone.now()
        )
        self.term = Term.objects.create(name="Term 1", session=self.session,
                    start_date=timezone.now(), end_date=timezone.now())

    def test_queryset_filtered_by_business_profile(self):
        form = FeeForm(business_profile=self.business)
        self.assertIn(self.class_level, form.fields["class_levels"].queryset)
        self.assertIn(self.term, form.fields["term"].queryset)
