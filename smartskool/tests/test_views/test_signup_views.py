from unittest.mock import patch
from django.urls import reverse
from rest_framework import status
from ..base_test_case import MyBaseTestCase
from smartskool.models import School, SchoolTeacherSponsor


class SignupSchoolUserTest(MyBaseTestCase):
    """
    Test the Creation of users, School, Teacher and Sponsor.
    """
    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_valid(self, mock_generate_sch_id):
        response = self.client.post(
            self.signup_school_url, self.valid_school_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("message", response.data)
        self.assertIn("user", response.data)
        self.assertIn("school", response.data)
        self.assertEqual(response.data['user']['email'], 'test@email.com')
        self.assertEqual(response.data['school']['school_id'], '123456')
        self.assertTrue(School.objects.count(), 2)
        self.assertTrue(School.objects.get(pk=2).school_id, 123456)

    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_fail_email_exists(self, mock_generate_sch_id):
        response = self.client.post(
            self.signup_school_url, self.duplicate_sch_email_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_fail_username_exists(self, mock_generate_sch_id):
        response = self.client.post(
            self.signup_school_url, self.duplicate_username_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_fail_schoolname_exists(self, mock_generate_sch_id):
        response = self.client.post(
            self.signup_school_url, self.duplicate_school_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school", response.data)

    def test_signup_a_teacher_user_valid(self):
        response = self.client.post(
            self.signup_users_url, self.valid_teacher_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("user", response.data)
        self.assertEqual(SchoolTeacherSponsor.objects.count(), 2)
        self.assertEqual(len(SchoolTeacherSponsor.objects.filter(role="teacher")), 1)
        self.assertEqual(SchoolTeacherSponsor.objects.get(
            pk=1).school.school_name, 'Test School')

    def test_signup_a_teacher_user_missing_username(self):
        response = self.client.post(
            self.signup_users_url, self.teacher_data_missing_username, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_signup_a_teacher_user_missing_email(self):
        response = self.client.post(
            self.signup_users_url, self.teacher_data_missing_email, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_signup_a_teacher_user_missing_role(self):
        response = self.client.post(
            self.signup_users_url, self.teacher_data_missing_role, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("role", response.data)

    def test_signup_a_teacher_user_duplicate_username(self):
        response = self.client.post(
            self.signup_users_url, self.teacher_data_missing_username, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_signup_a_sponsor_user_valid(self):
        response = self.client.post(
            self.signup_users_url, self.valid_sponsor_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("user", response.data)
        self.assertEqual(SchoolTeacherSponsor.objects.count(), 2)
        self.assertEqual(len(SchoolTeacherSponsor.objects.filter(role="sponsor")), 2)

    def test_signup_a_sponsor_user_duplicate_email(self):
        response = self.client.post(
            self.signup_users_url, self.sponsor_data_duplicate_email, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_signup_a_sponsor_user_invalid_school(self):
        response = self.client.post(
            self.signup_users_url, self.sponsor_data_invalid_school_id, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)

    def test_signup_a_sponsor_user_missing_school(self):
        response = self.client.post(
            self.signup_users_url, self.invalid_sponsor_data_school_missing, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)

    @patch("smartskool.models.Student.generate_unique_student_id", return_value='123456')
    def test_add_student_valid(self, mock_id):
        url = self.Base_url + 'add-student/'
        data = {
            "first_name": "test",
            "last_name": "Student",
            "sex": "Female",
            "date_of_birth": "2010-05-12",
            "school_id": 123400,
            "sponsor_id": 1
        }
        response = self.client.post(url, data, formart="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("data", response.data)
        sponsor = SchoolTeacherSponsor.objects.get(pk=1)
        self.assertEqual(len(sponsor.sponsored_students.all()), 1)
        url = self.Base_url + 'manage-students/123400/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)


    @patch("smartskool.models.Student.generate_unique_student_id", return_value='123456')
    def test_add_student_invalid_missing_school_id(self, mock_id):
        url = self.Base_url + 'add-student/'
        data = {
            "first_name": "test",
            "last_name": "Student",
            "sex": "Female",
            "date_of_birth": "2010-05-12",
            "sponsor_id": 1
        }
        response = self.client.post(url, data, formart="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("school_id", response.data)
        
