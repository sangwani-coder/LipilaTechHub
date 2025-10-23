from unittest.mock import patch
from types import SimpleNamespace
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.test import TestCase

from commanddesk.models import Business
from skoolbit.models import SchoolProfile, AcademicSession, Term
from skoolbit.utils import set_school_session, get_user_school
User = get_user_model()

class UtilsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@example.com', role='admin', password="pass1234")
        self.business = Business.objects.create(name="Test Business", admin=self.admin)
        self.school = SchoolProfile.objects.create(
            business=self.business,
            name="Test School",
            is_tertiary=False
        )

    def test_set_school_session_with_current_session_and_term(self):
        # create current session and term for the school
        session = AcademicSession.objects.create(
            school=self.school,
            name="2025/2026",
            is_current=True,
            start_date=timezone.now(), end_date=timezone.now()
        )
        term = Term.objects.create(
            session=session,
            name="Term 1",
            is_current=True,
            start_date=timezone.now(), end_date=timezone.now()
        )

        request = SimpleNamespace(session={})
        set_school_session(request, self.school)

        self.assertIn('is_tertiary', request.session)
        self.assertEqual(request.session['is_tertiary'], self.school.is_tertiary)
        self.assertEqual(request.session['school_profile_id'], self.school.id)
        self.assertEqual(request.session['school_session'], session.name)
        self.assertEqual(request.session['school_term'], term.name.upper())

    def test_set_school_session_without_current_session(self):
        # ensure no current session exists
        AcademicSession.objects.filter(school=self.school).delete()

        request = SimpleNamespace(session={})
        set_school_session(request, self.school)

        self.assertIsNone(request.session.get('school_session'))
        self.assertIsNone(request.session.get('school_term'))
        # is_tertiary still set to False (per implementation it is set before session checks)
        self.assertEqual(request.session.get('is_tertiary'), self.school.is_tertiary)

    @patch('skoolbit.utils.get_business_profile')
    def test_get_user_school_for_admin_uses_get_business_profile(self, mock_get_business):
        mock_get_business.return_value = self.business
        user = SimpleNamespace(role='admin')
        result = get_user_school(user)
        self.assertIsNotNone(result)
        self.assertEqual(result, self.school)
        mock_get_business.assert_called_once_with(user)

    def test_get_user_school_for_non_admin_uses_user_business(self):
        # create a different business and school and attach to "user"
        admin = User.objects.create_user(
            email='admin2@example.com', role='admin', password="pass1234")
        other_business = Business.objects.create(name="Other Business", admin=admin)
        other_school = SchoolProfile.objects.create(
            business=other_business,
            name="Other School",
            is_tertiary=True
        )
        user = SimpleNamespace(role='teacher', business=other_business)
        result = get_user_school(user)
        self.assertIsNotNone(result)
        self.assertEqual(result, other_school)

    def test_get_user_school_returns_none_if_no_school(self):
        orphan_business = Business.objects.create(name="Orphan Business", admin=self.admin)
        user = SimpleNamespace(role='teacher', business=orphan_business)
        result = get_user_school(user)
        self.assertIsNone(result)