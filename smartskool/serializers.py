from rest_framework import serializers
from smartskool.models import (
    Payment, Student, Teacher, Classroom, Announcement, Communication, Sponsor)

from django.contrib.auth.models import User
from .models import School, UserSchool, SponsorSchool
from django.contrib.auth import authenticate


class AssignUserToSchoolSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    school_id = serializers.IntegerField()
    role = serializers.ChoiceField(choices=["admin", "teacher", "staff"])

    def validate(self, data):
        # Check if the user exists
        try:
            data['user'] = User.objects.get(id=data['user_id'])
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"user_id": "User does not exist."})

        # Check if the school exists
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "School does not exist."})

        # Check if the user is already assigned to the school
        if UserSchool.objects.filter(user=data['user'], school=data['school']).exists():
            raise serializers.ValidationError(
                "User is already assigned to this school.")

        return data

    def create(self, validated_data):
        # Create and return the UserSchool record
        return UserSchool.objects.create(
            user=validated_data['user'],
            school=validated_data['school'],
            role=validated_data['role']
        )


class SignupSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)
    email = serializers.EmailField()
    school_name = serializers.CharField(max_length=255, required=False)
    firstname = serializers.CharField(max_length=255, required=False)
    lastname = serializers.CharField(max_length=255, required=False)
    address = serializers.CharField()
    phone = serializers.CharField(max_length=15)
    user_category = serializers.CharField(max_length=15)

    def validate(self, data):
        # Check if the username already exists
        if User.objects.filter(username=data['username']).exists():
            raise serializers.ValidationError(
                {"username": "This username is already taken."})

        # Check if the email already exists
        if User.objects.filter(email=data['email']).exists():
            raise serializers.ValidationError(
                {"email": "A user with this email already exists."})

        return data

    def create(self, validated_data):
        # Create the user
        user = User.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data.get('firstname', ''),
            last_name=validated_data.get('lastname', ''),
            password=validated_data['password'],
            email=validated_data['email']
        )

        if validated_data.get('user_category') == "sponsor":
            sponsor = Sponsor.objects.create(
                user=user,
                phone=validated_data['phone'],
                address=validated_data.get('address', '')
            )
            return user, sponsor
        elif validated_data.get('user_category') == "school":
            # Create the school
            school = School.objects.create(
                name=validated_data['school_name'],
                address=validated_data['address'],
                phone=validated_data['phone'],
                email=validated_data['email'],
                owner=user
            )

            return user, school


class LoginSerializer(serializers.Serializer):
    school_id = serializers.IntegerField()
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        # Check if the school exists
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "Invalid school ID."})

        # Authenticate the user
        user = authenticate(
            username=data['username'], password=data['password'])
        if user is None:
            raise serializers.ValidationError(
                {"non_field_errors": "Invalid username or password."})

        # Check if the user belongs to the school
        if not UserSchool.objects.filter(user=user, school=data['school']).exists():
            raise serializers.ValidationError(
                {"non_field_errors": "User is not associated with this school."})

        data['user'] = user
        return data


class PaymentSerializer(serializers.ModelSerializer):
    school_id = serializers.IntegerField()
    student_id = serializers.IntegerField()

    class Meta:
        model = Payment
        fields = [
            "id", "school_id", "student_id", "amount", "date", "status",
            "purpose", "term", "description"
        ]
        read_only_fields = ["id", "date", "status"]

    def validate(self, data):
        # Validate school
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError({"school_id": "School does not exist."})

        # Validate student
        try:
            data['student'] = Student.objects.get(id=data['student_id'])
        except Student.DoesNotExist:
            raise serializers.ValidationError({"student_id": "Student does not exist."})

        # Validate amount
        if data['amount'] <= 0:
            raise serializers.ValidationError({"amount": "Amount must be greater than zero."})

        return data

    def create(self, validated_data):
        # Remove write-only fields (school_id, student_id) from validated_data
        validated_data.pop("school_id", None)
        validated_data.pop("student_id", None)
        return super().create(validated_data)


class StudentSerializer(serializers.ModelSerializer):
    sponsor_id = serializers.IntegerField(required=False, allow_null=True)
    school_id = serializers.IntegerField()
    classroom_id = serializers.IntegerField()
    created_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Student
        fields = [
            'id', 'first_name', 'last_name', 'sex', 'date_of_birth', 
            'school_id', 'sponsor_id', 'classroom_id', 'created_at',
        ]

    def validate(self, data):
        # Validate school
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError({"school_id": "School does not exist."})

        # Validate classroom
        try:
            data['classroom'] = Classroom.objects.get(id=data['classroom_id'])
        except Classroom.DoesNotExist:
            raise serializers.ValidationError({"classroom_id": "Classroom does not exist."})

        # Validate sponsor if provided
        sponsor_id = data.get('sponsor_id')
        if sponsor_id:
            try:
                data['sponsor'] = Sponsor.objects.get(id=sponsor_id)
            except Sponsor.DoesNotExist:
                raise serializers.ValidationError({"sponsor_id": "Sponsor does not exist."})
        else:
            # Create self-sponsorship if no sponsor is provided
            user = self.context['request'].user  # Assuming authenticated user as the sponsor
            sponsor, _ = Sponsor.objects.get_or_create(
                user=user,
                defaults={'phone': '', 'address': 'Self-sponsored'}
            )
            data['sponsor'] = sponsor

        return data

    def create(self, validated_data):
        return Student.objects.create(
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            sex=validated_data['sex'],
            date_of_birth=validated_data['date_of_birth'],
            school=validated_data['school'],
            sponsor=validated_data['sponsor'],
            classroom=validated_data['classroom']
        )


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = ['id', 'name', 'email', 'subject', 'phone']


class ClassroomSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    school_id = serializers.IntegerField(write_only=True)  # Input only
    name = serializers.CharField(max_length=150)
    grade = serializers.CharField(max_length=150)
    teacher = serializers.CharField(
        source="teacher.user", read_only=True, required=False)  # Output only
    school = serializers.CharField(
        source="school.name", read_only=True)  # Output only

    def validate(self, data):
        # Validate school
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "Invalid school ID."})

        # Validate teacher if provided
        if data.get('teacher_id'):
            try:
                data['teacher'] = Teacher.objects.get(id=data['teacher_id'])
            except Teacher.DoesNotExist:
                raise serializers.ValidationError(
                    {"teacher_id": "Invalid teacher ID."})
        else:
            data['teacher'] = None

        return data

    def create(self, validated_data):
        school = validated_data.pop('school')
        teacher = validated_data.pop('teacher', None)
        classroom = Classroom.objects.create(
            name=validated_data['name'],
            school=school,
            grade=validated_data['grade'],
            teacher=teacher
        )
        return classroom

    def update(self, instance, validated_data):
        # school = validated_data.pop('school')
        teacher = validated_data.pop('teacher', None)
        instance.name = validated_data.get(
            'name', instance.name)  # Ensure it's not a tuple
        instance.grade = validated_data.get('grade', instance.grade)
        instance.teacher = teacher
        instance.save()
        return instance


class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcement
        fields = ['id', 'title', 'message', 'date']


class StudentProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        # Include necessary progress-related fields
        fields = ['id', 'name', 'progress']


class SponsorSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField()

    class Meta:
        model = Sponsor
        fields = ['user_id', 'phone', 'address']

    def validate(self, data):
        # Check if user exists
        try:
            data['user'] = User.objects.get(id=data['user_id'])
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"user_id": "User does not exist."})
        return data

    def create(self, validated_data):
        return Sponsor.objects.create(
            user=validated_data['user'],
            phone=validated_data['phone'],
            address=validated_data.get('address', '')
        )


class AssignSponsorToSchoolSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    school_id = serializers.IntegerField()
    role = serializers.ChoiceField(choices=["parent", "guardian", "other"])

    def validate(self, data):
        # Check if the user exists
        try:
            data['user'] = Sponsor.objects.get(id=data['user_id'])
        except Sponsor.DoesNotExist:
            raise serializers.ValidationError(
                {"user_id": "User does not exist."})

        # Check if the school exists
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "School does not exist."})

        # Check if the user is already assigned to the school
        if SponsorSchool.objects.filter(user=data['user'], school=data['school']).exists():
            raise serializers.ValidationError(
                "User is already assigned to this school.")

        return data

    def create(self, validated_data):
        # Create and return the UserSchool record
        return SponsorSchool.objects.create(
            user=validated_data['user'],
            school=validated_data['school'],
            role=validated_data['role']
        )


class CommunicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Communication
        fields = ['id', 'title', 'message', 'date']
