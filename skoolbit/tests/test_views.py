from django.test import TestCase, RequestFactory, Client
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.contrib.messages.storage.fallback import FallbackStorage
import datetime
from django.utils import timezone
from unittest.mock import patch, MagicMock
from unittest import skip
from commanddesk.decorators import admin_role_required
from commanddesk.models import Business
from skoolbit.models import (
    SchoolProfile, AcademicSession, Term, ClassLevel, Event,
    Student, Teacher, Fee, Subject, Pupil
)
from skoolbit.forms import (
    TeacherCreateForm, EventForm
)

from skoolbit import views

User = get_user_model()


class SkoolbitViewTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.client = Client()
        self.admin = User.objects.create_user(
            email='admin@example.com', role='admin', password="testpass123")
        self.admin_user = User.objects.create_user(
            email='admin@test.com', password='testpass123', role='admin')
        self.business_profile = Business.objects.create(name="Test Business", admin=self.admin, category='education')
        self.business_profile2 = Business.objects.create(name="Test Business", admin=self.admin_user, category='education')
            
        # Create test users
        
        self.teacher_user = User.objects.create_user(
            email='teacher@test.com',
            password='testpass123',
            role='teacher',
            business=self.business_profile
        )
        self.student_user = User.objects.create_user(
            email='student@test.com',
            password='testpass123',
            role='student',
            business=self.business_profile2
        )
        
        # Create school profile
        self.school_profile = SchoolProfile.objects.create(
            business=self.business_profile,
            name='Test School'
        )
        self.college_profile = SchoolProfile.objects.create(
            business=self.business_profile2,
            name='Test School',
            is_tertiary=True
        )
        
        # Create academic session
        self.session = AcademicSession.objects.create(
            school=self.school_profile,
            name='2024-2025',
            start_date=datetime.date(2024, 9, 1),
            end_date=datetime.date(2025, 6, 30),
            is_current=True,
        )
        
        # Create term
        self.term = Term.objects.create(
            session=self.session,
            name='First Term',
            start_date=datetime.date(2024, 9, 1),
            end_date=datetime.date(2024, 12, 15),
            is_current=True,
        )
        
        # Create class level
        self.class_level = ClassLevel.objects.create(
            school=self.school_profile,
            name='Grade 1',
        )
        self.college_class_level = ClassLevel.objects.create(
            school=self.college_profile,
            name='Math101',
        )
        # Create teacher
        self.teacher = Teacher.objects.create(
            user=self.teacher_user,
            school=self.school_profile,
            staff_id='T001'
        )
        
        # Create event
        self.event = Event.objects.create(
            school=self.school_profile,
            title='Test Event',
            start_date=timezone.now(),
            end_date=timezone.now() + datetime.timedelta(days=1)
        )
        
        # Create student
        self.student = Student.objects.create(
            user=self.student_user,
            class_level=self.college_class_level,
            admission_number='S001'
        )

        # Create pupil
        self.pupil = Pupil.objects.create(
            first_name='Pupil',
            last_name='One',
            class_level=self.class_level,
            admission_number='P001'
        )
        
        # Create subject
        self.subject = Subject.objects.create(
            school=self.school_profile,
            name='Mathematics',
            code='MATH'
        )
        
        # Create fee
        self.fee = Fee.objects.create(
            term=self.term,
            name='Tuition Fee',
            amount=1000.00
        )
        self.fee.class_levels.add(self.class_level)

              

    def _add_messages_to_request(self, request):
        """Helper to add messages storage to request"""
        setattr(request, 'session', 'session')
        messages = FallbackStorage(request)
        setattr(request, '_messages', messages)
        return request

    def _create_authenticated_request(self, user, url='/'):
        """Helper to create authenticated request"""
        self.client.login(email=user.email, password='testpass123')
        response = self.client.get(url)
        return response

    # --- Event Views Tests ---
    @patch('skoolbit.views.get_user_school')
    def test_event_list(self, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/events/')
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('events', response.context)

    @patch('skoolbit.views.get_user_school')
    @patch('skoolbit.views.get_business_profile')
    def test_event_create_get(self, mock_get_business, mock_get_school):
        mock_get_school.return_value = self.school_profile
        mock_get_business.return_value = self.business_profile
        response = self._create_authenticated_request(self.admin, url='/skoolbit/events/create/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)

    @skip("Skipping attendee functionality test")
    @patch('skoolbit.views.get_user_school')
    @patch('skoolbit.views.get_business_profile')
    def test_event_create_post(self, mock_get_business, mock_get_school):
        mock_get_school.return_value = self.school_profile
        mock_get_business.return_value = self.business_profile
        
        request = self.factory.post('/', {
            'title': 'New Event',
            'start_date': timezone.now(),
            'end_date': timezone.now() + datetime.timedelta(days=1)
        })
        request.user = self.admin_user
        request = self._add_messages_to_request(request)
        
        with patch.object(EventForm, 'is_valid', return_value=True):
            with patch.object(EventForm, 'save') as mock_save:
                mock_event = MagicMock()
                mock_save.return_value = mock_event
                
                response = views.event_create(request)
                
                self.assertEqual(response.status_code, 302)
                mock_save.assert_called_once_with(commit=False)
                mock_event.save.assert_called_once()

    @patch('skoolbit.views.get_object_or_404')
    @patch('skoolbit.views.get_business_profile')
    def test_event_update_get(self, mock_get_business, mock_get_object):
        mock_get_business.return_value = self.business_profile
        mock_get_object.return_value = self.event
        
        response = self._create_authenticated_request(self.admin, url='/skoolbit/events/1/edit/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)

    @patch('skoolbit.views.get_object_or_404')
    @patch('skoolbit.views.get_business_profile')
    def test_event_delete(self, mock_get_business, mock_get_object):
        mock_get_business.return_value = self.business_profile
        mock_get_object.return_value = self.event
        
        request = self.factory.post('/')
        request.user = self.admin_user
        request = self._add_messages_to_request(request)
        
        response = views.event_delete(request, pk=1)
        
        self.assertEqual(response.status_code, 302)

    # --- Teacher Views Tests ---
    @patch('skoolbit.views.get_user_school')
    def test_teacher_list(self, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/teachers/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('teachers', response.context)

    @patch('skoolbit.views.get_business_profile')
    def test_teacher_create_get(self, mock_get_business):
        mock_get_business.return_value = self.business_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/teachers/add/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('form', response.context)

    # skip subjects save
    @skip("Skipping subjects functionality test")
    @patch('skoolbit.views.get_user_school')
    @patch('skoolbit.views.get_business_profile')
    def test_teacher_create_post(self, mock_get_business, mock_get_school):
        mock_get_school.return_value = self.school_profile
        mock_get_business.return_value = self.business_profile
        
        request = self.factory.post('/', {
            'user': self.teacher_user.id,
            'staff_id': 'T002'
        })
        request.user = self.admin_user
        request = self._add_messages_to_request(request)
        
        with patch.object(TeacherCreateForm, 'is_valid', return_value=True):
            with patch.object(TeacherCreateForm, 'save_m2m') as mock_save:
                mock_teacher = MagicMock()
                mock_save.return_value = mock_teacher
                
                response = views.teacher_create(request)
                
                self.assertEqual(response.status_code, 302)

    def test_teacher_detail(self):
        response = self._create_authenticated_request(self.admin_user, url=f'/skoolbit/teachers/{self.teacher.pk}/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('teacher', response.context)

    @patch('skoolbit.views.get_user_school')
    def test_teacher_delete(self, mock_get_school):
        mock_get_school.return_value = self.school_profile
        
        request = self.factory.post('/')
        request.user = self.admin_user
        request = self._add_messages_to_request(request)
        
        response = views.teacher_delete(request, pk=self.teacher.pk)
        
        self.assertEqual(response.status_code, 302)

    # --- School User Views Tests ---
    @patch('skoolbit.views.get_business_profile')
    def test_user_list(self, mock_get_business):
        mock_get_business.return_value = self.business_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/users/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('users', response.context)

    @patch('skoolbit.views.get_business_profile')
    def test_user_detail(self, mock_get_business):
        mock_get_business.return_value = self.business_profile
        response = self._create_authenticated_request(self.admin, url=f'/skoolbit/users/{self.teacher_user.pk}/')
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('user', response.context)

    @patch('skoolbit.views.get_business_profile')
    def test_user_detail_not_authorized(self, mock_get_business):
        mock_get_business.return_value = self.business_profile2
        response = self._create_authenticated_request(self.admin_user, url=f'/skoolbit/users/{self.teacher_user.pk}/')
        
        self.assertEqual(response.status_code, 404)
        self.assertIn('user', response.context)

    # --- Student Views Tests ---
    @patch('skoolbit.views.get_user_school')
    def test_student_list_tertiary(self, mock_get_school):
        mock_get_school.return_value = self.college_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/students/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('students', response.context)
        self.assertTemplateUsed(response, 'skoolbit/students/student_list.html')

    @patch('skoolbit.views.get_user_school')
    def test_student_list_non_tertiary(self, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/students/')
                        
        self.assertEqual(response.status_code, 200)
        self.assertIn('students', response.context)
        self.assertTemplateUsed(response, 'skoolbit/pupils/pupil_list.html')

    def test_student_detail_tertiary(self):
        response = self._create_authenticated_request(
            self.admin_user, url=f'/skoolbit/students/{self.student.pk}/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('student', response.context)

    def test_student_detail_none_tertiary(self):
        response = self._create_authenticated_request(
            self.admin, url=f'/skoolbit/students/{self.pupil.pk}/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('student', response.context)

    def test_student_detail_not_authorized(self):
        response = self._create_authenticated_request(
            self.admin, url=f'/skoolbit/students/{self.student.pk}/')
        self.assertEqual(response.status_code, 404)

    def test_student_detail_not_authorized_tertiary(self):
        response = self._create_authenticated_request(
            self.admin_user, url=f'/skoolbit/students/{self.pupil.pk}/')
        self.assertEqual(response.status_code, 404)
    

    # --- Subject Views Tests ---
    @patch('skoolbit.views.get_user_school')
    def test_subject_list(self, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/subjects/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('subjects', response.context)

    # --- Fee Views Tests ---
    @patch('skoolbit.views.get_user_school')
    def test_fee_list(self, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/fees/')
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('fees', response.context)

    # --- Academic Session Views Tests ---
    @patch('skoolbit.views.get_user_school')
    @patch('skoolbit.views.set_school_session')
    def test_session_list(self, mock_set_session, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/sessions/')
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('sessions', response.context)

    # --- Term Views Tests ---
    @patch('skoolbit.views.get_user_school')
    @patch('skoolbit.views.set_school_session')
    def test_term_list(self, mock_set_session, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/terms/')
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('terms', response.context)

    # --- Class Level Views Tests ---
    @patch('skoolbit.views.get_user_school')
    def test_classlevel_list(self, mock_get_school):
        mock_get_school.return_value = self.school_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/classlevels/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('classes', response.context)

    # --- School Profile Views Tests ---
    @patch('skoolbit.views.get_business_profile')
    def test_school_profile_update_get(self, mock_get_business):
        mock_get_business.return_value = self.business_profile
                
        with patch.object(SchoolProfile.objects, 'filter') as mock_filter:
            mock_filter.return_value.first.return_value = self.school_profile
            response = self._create_authenticated_request(self.admin_user, url='/skoolbit/school/1/edit/')
            
            self.assertEqual(response.status_code, 200)
            self.assertIn('form', response.context)

    def test_index(self):
        response = self.client.get('/skoolbit/')        
        self.assertEqual(response.status_code, 200)
        self.assertIn('show_feature', response.context)
        self.assertTemplateUsed(response, 'skoolbit/school/index.html')

    # --- Dashboard Views Tests ---
    @patch('skoolbit.views.get_business_profile')
    @patch('skoolbit.views.set_school_session')
    def test_dashboard(self, mock_set_session, mock_get_business):
        mock_get_business.return_value = self.business_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/dashboard/')
        
        with patch.object(SchoolProfile.objects, 'filter') as mock_filter:
            mock_filter.return_value.first.return_value = self.school_profile
            
            self.assertEqual(response.status_code, 200)
            self.assertIn('school_profile', response.context)

    def test_role_selection(self):
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/select-role/')
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('last_login', self.client.session)

    def test_teacher_dashboard(self):
        response = self._create_authenticated_request(self.teacher_user, url='/skoolbit/teacher/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('last_login', self.client.session)

    def test_guardian_dashboard(self):
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/parent/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('last_login', self.client.session)

    def test_student_dashboard(self):
        response = self._create_authenticated_request(self.student_user, url='/skoolbit/student/')
                
        self.assertEqual(response.status_code, 200)
        self.assertIn('last_login', self.client.session)

    # --- Permission Tests ---
    def test_admin_required_decorator(self):
        """Test that admin_required decorator redirects non-admin users"""
        response = self._create_authenticated_request(self.student_user, url='/skoolbit/dashboard/')
        
        # Mock a view that requires admin role
        @admin_role_required
        def mock_admin_view(request):
            return "Admin view"
                
        # Should redirect non-admin users
        self.assertEqual(response.status_code, 302)

    # --- Error Handling Tests ---
    @patch('skoolbit.views.get_business_profile')
    def test_user_list_no_business_profile(self, mock_get_business):
        mock_get_business.return_value = None
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/users/')
                
        self.assertEqual(response.status_code, 302)  # Redirect to console

    @patch('skoolbit.views.get_business_profile')
    def test_dashboard_non_education_business(self, mock_get_business):
        self.business_profile.category = 'other'
        mock_get_business.return_value = self.business_profile
        response = self._create_authenticated_request(self.admin_user, url='/skoolbit/dashboard/')
                
        self.assertEqual(response.status_code, 302)  # Redirect to console

    # --- Form Validation Tests ---
    @patch('skoolbit.views.get_user_school')
    @patch('skoolbit.views.get_business_profile')
    def test_event_create_invalid_form(self, mock_get_business, mock_get_school):
        mock_get_school.return_value = self.school_profile
        mock_get_business.return_value = self.business_profile
        
        request = self.factory.post('/', {})  # Empty data
        request.user = self.admin_user
        request = self._add_messages_to_request(request)
        
        with patch.object(EventForm, 'is_valid', return_value=False):
            response = views.event_create(request)
            
            self.assertEqual(response.status_code, 200)  # Stays on form page

    # --- Session Management Tests ---
    def test_set_school_session_integration(self):
        """Test that set_school_session properly sets session variables"""
        response = self._create_authenticated_request(self.admin, url='/skoolbit/sessions/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session['is_tertiary'], False)
        self.assertEqual(self.client.session['school_profile_id'], self.school_profile.id)
        self.assertEqual(self.client.session['school_session'], '2024-2025')
        self.assertEqual(self.client.session['school_term'], self.term.name.upper())
        self.assertIn('sessions', response.context)

    # --- Message Tests ---
    @skip("Skipping attendee functionality test")
    @patch('skoolbit.views.get_user_school')
    @patch('skoolbit.views.get_business_profile')
    def test_success_messages(self, mock_get_business, mock_get_school):
        mock_get_school.return_value = self.school_profile
        mock_get_business.return_value = self.business_profile
        
        request = self.factory.post('/')
        request.user = self.admin_user
        request = self._add_messages_to_request(request)
        
        with patch.object(EventForm, 'is_valid', return_value=True):
            with patch.object(EventForm, 'save') as mock_save:
                mock_event = MagicMock()
                mock_save.return_value = mock_event
                
                response = views.event_create(request)
                
                # Check that success message was added
                messages = list(get_messages(request))
                self.assertEqual(len(messages), 1)
                self.assertIn('success', messages[0].tags)

    # --- Template Tests ---
    def test_correct_templates_used(self):
        """Test that views use correct templates"""
        self.client.login(email='admin@test.com', password='testpass123')
        with patch('skoolbit.views.get_user_school', return_value=self.school_profile):
                        
            response = self.client.get('/skoolbit/events/')
            self.assertTemplateUsed(response, 'skoolbit/events/event_list.html')
            
            response = self.client.get('/skoolbit/teachers/')
            self.assertTemplateUsed(response, 'skoolbit/teachers/teacher_list.html')
            
            response = self.client.get('/skoolbit/students/')
            self.assertTemplateUsed(response, 'skoolbit/pupils/pupil_list.html')