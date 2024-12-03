from django.test import TestCase
from rest_framework.exceptions import ValidationError
from django.contrib.auth.models import User
from smartskool.models import School, UserSchool, Classroom
from smartskool.serializers import ClassroomSerializer


class SerializerTestsSetup(TestCase):
    def setUp(self):
        # Create a user
        self.user = User.objects.create_user(
            username="teacher", password="password123", email="teacher@example.com"
        )
        # Create a school
        self.school = School.objects.create(
            school_name="Test School", school_address="123 Street", school_phone="1234567890", school_email="school@example.com", owner=self.user
        )
        # Assign the user to the school
        self.user_school = UserSchool.objects.create(
            user=self.user, school=self.school, role="teacher"
        )


class ClassroomSerializerValidationTests(SerializerTestsSetup):
    def test_valid_data(self):
        data = {
            "school_id": self.school.school_id,
            "name": "Classroom A",
            "grade": "Grade 5",
            'tuition_fee':130
        }
        serializer = ClassroomSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        validated_data = serializer.validated_data
        self.assertEqual(validated_data["school"], self.school)
        self.assertIsNone(validated_data.get("teacher"))

    def test_invalid_school_id(self):
        data = {
            "school_id": 999,  # Invalid school_id
            "name": "Classroom A",
            "grade": "Grade 5",
            'tuition_fee':130
        }
        serializer = ClassroomSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("school_id", serializer.errors)

    def test_valid_teacher_id(self):
        data = {
            "school_id": self.school.school_id,
            "name": "Classroom B",
            "grade": "Grade 5",
            'tuition_fee':130,
            "teacher_id": self.user_school.id
        }
        serializer = ClassroomSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(
            serializer.validated_data["teacher"], self.user_school)

    def test_invalid_teacher_id(self):
        data = {
            "school_id": self.school.school_id,
            "name": "Classroom B",
            "grade": "Grade 5",
            'tuition_fee':130,
            "teacher_id": 999  # Invalid teacher_id
        }
        serializer = ClassroomSerializer(data=data)
        # self.assertFalse(serializer.is_valid())
        self.assertIn("teacher_id", serializer.errors)


class ClassroomSerializerCreateTests(SerializerTestsSetup):
    def test_create_classroom(self):
        data = {
            "school_id": self.school.school_id,
            "name": "Classroom A",
            "grade": "Grade 6",
            'tuition_fee':130,
            "teacher_id": self.user_school.id
        }
        serializer = ClassroomSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        classroom = serializer.save()
        self.assertIsInstance(classroom, Classroom)
        self.assertEqual(classroom.name, "Classroom A")
        self.assertEqual(classroom.grade, "Grade 6")
        self.assertEqual(classroom.school, self.school)
        self.assertEqual(classroom.teacher, self.user_school)

    def test_create_without_teacher(self):
        data = {
            "school_id": self.school.school_id,
            "name": "Classroom B",
            "grade": "Grade 5",
            'tuition_fee':130
        }
        serializer = ClassroomSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        classroom = serializer.save()
        self.assertIsInstance(classroom, Classroom)
        self.assertEqual(classroom.name, "Classroom B")
        self.assertEqual(classroom.grade, "Grade 5")
        self.assertEqual(classroom.school, self.school)
        self.assertIsNone(classroom.teacher)


class ClassroomSerializerUpdateTests(SerializerTestsSetup):
    def setUp(self):
        super().setUp()
        self.classroom = Classroom.objects.create(
            name="Classroom A",
            grade="Grade 4",
            school=self.school,
            teacher=self.user_school,
            tuition_fee=120
        )

    def test_update_classroom(self):
        data = {
            "name": "Updated Classroom",
            "school_id": self.school.school_id,
            "grade": "Grade 5",
            "teacher_id": self.user_school.id,
            'tuition_fee':130,
        }
        serializer = ClassroomSerializer(
            instance=self.classroom, data=data, partial=True)
        self.assertTrue(serializer.is_valid())
        updated_classroom = serializer.save()
        self.assertEqual(updated_classroom.name, "Updated Classroom")
        self.assertEqual(updated_classroom.grade, "Grade 5")
        self.assertEqual(updated_classroom.teacher, self.user_school)

    def test_update_without_teacher(self):
        data = {
            "school_id": self.school.school_id,
            "name": "Classroom Without Teacher",
            "grade": "Grade 6",
            'tuition_fee':140
        }
        serializer = ClassroomSerializer(
            instance=self.classroom, data=data, partial=True)
        self.assertTrue(serializer.is_valid())
        updated_classroom = serializer.save()
        self.assertEqual(updated_classroom.name, "Classroom Without Teacher")
        self.assertEqual(updated_classroom.grade, "Grade 6")
      
