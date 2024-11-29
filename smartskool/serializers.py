from rest_framework import serializers
from smartskool.models import (
    Payment, Student, Teacher, Classroom, Announcement, Communication, Parent)


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'parent', 'amount', 'date', 'status', 'description']


class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ['id', 'parent', 'name', 'grade', 'progress']


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = ['id', 'name', 'email', 'subject', 'phone']


class ClassroomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classroom
        fields = ['id', 'name', 'grade', 'teacher']


class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcement
        fields = ['id', 'title', 'message', 'date']


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'amount', 'date', 'status', 'description']


class StudentProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        # Include necessary progress-related fields
        fields = ['id', 'name', 'progress']


class ParentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Parent
        fields = ['id', 'name', 'email', 'phone']


class CommunicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Communication
        fields = ['id', 'title', 'message', 'date']
