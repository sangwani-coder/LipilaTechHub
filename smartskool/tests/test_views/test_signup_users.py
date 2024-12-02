from rest_framework.test import APITestCase
from unittest.mock import patch
from django.urls import reverse
from rest_framework import status
from ..base_test_case import BaseTestCase


class SignupUserTest(BaseTestCase):
    """
    Test the Creation of users, School, Teacher and Sponsor.
    """
    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_valid(self, mock_generate_sch_id):
        response = self.client.post(self.signup_school_url, self.valid_school_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED )
        self.assertIn( "message", response.data)
        self.assertIn( "user", response.data)
        self.assertIn( "school", response.data)
        self.assertEqual(response.data['user']['email'], 'test@email.com')
        self.assertEqual(response.data['school']['school_id'], '123456')

    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_fail_email_exists(self, mock_generate_sch_id):
        response = self.client.post(self.signup_school_url, self.duplicate_sch_email_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn( "email", response.data)
        
        
    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_fail_username_exists(self, mock_generate_sch_id):
        response = self.client.post(self.signup_school_url, self.duplicate_username_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn( "username", response.data)

    @patch("smartskool.models.School.generate_unique_school_id", return_value='123456')
    def test_signup_a_school_fail_schoolname_exists(self, mock_generate_sch_id):
        response = self.client.post(self.signup_school_url, self.duplicate_school_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn( "school", response.data)
