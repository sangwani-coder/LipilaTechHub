from ..base_test_case import MyBaseTestCase
from smartskool.models import School, SchoolTeacherSponsor
from smartskool.serializers import LoginSerializer

class LoginSerializerTests(MyBaseTestCase):
    def test_valid_login(self):
        SchoolTeacherSponsor.objects.create(user=self.user, school=self.school, role="teacher")
        data = {"school_id": self.school.school_id, "username": "testuser", "password": "password123"}
        serializer = LoginSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["user"], self.user)

    def test_invalid_school_id(self):
        data = {"school_id": 999, "username": "testuser", "password": "password123"}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("school_id", serializer.errors)

    def test_invalid_user_credentials(self):
        data = {"school_id": self.school.school_id, "username": "wronguser", "password": "wrongpass"}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)

    def test_user_not_associated_with_school(self):
        other_school = School.objects.create(school_name="Other School", owner=self.user, school_address="789 Street", school_phone="5555555555", school_email="other@example.com")
        data = {"school_id": other_school.school_id, "username": "testuser", "password": "password123"}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)
