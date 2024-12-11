from ..base_test_case import MyBaseTestCase
from smartskool.models import SchoolTeacherSponsor
from smartskool.serializers import AssignUserToSchoolSerializer
from django.contrib.auth.models import User


class AssignUserToSchoolSerializerTests(MyBaseTestCase):
    def test_valid_data(self):
        user = User.objects.create_user(
            username="testadmin", password="password123", email="test@example.com")
        data = {"user_id": user.id, "school_id": self.school.school_id, "role": "teacher"}
        serializer = AssignUserToSchoolSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user_school = serializer.save()
        self.assertEqual(user_school.user, user)
        self.assertEqual(user_school.school, self.school)
        self.assertEqual(user_school.role, "teacher")

    def test_user_does_not_exist(self):
        data = {"user_id": 999, "school_id": self.school.school_id, "role": "admin"}
        serializer = AssignUserToSchoolSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("user_id", serializer.errors)

    def test_school_does_not_exist(self):
        data = {"user_id": self.user.id, "school_id": 999, "role": "admin"}
        serializer = AssignUserToSchoolSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("school_id", serializer.errors)

    def test_user_already_assigned(self):
        SchoolTeacherSponsor.objects.create(user=self.user, school=self.school, role="admin")
        data = {"user_id": self.user.id, "school_id": self.school.school_id, "role": "admin"}
        serializer = AssignUserToSchoolSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("schoolteachersponsor", serializer.errors)
