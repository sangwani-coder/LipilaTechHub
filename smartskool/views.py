from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import (
    Payment, Student, Teacher, Classroom, Announcement, Communication,
    Parent, User, UserSchool, School)
from .serializers import (
    PaymentSerializer,
    StudentProgressSerializer,
    ParentProfileSerializer,
    CommunicationSerializer
)

from .serializers import (
    AssignUserToSchoolSerializer,
    StudentSerializer,
    TeacherSerializer,
    ClassroomSerializer,
    AnnouncementSerializer,
)
from django.db.models import Sum
from .serializers import SignupSerializer, LoginSerializer
from rest_framework.authtoken.models import Token  # Using DRF Token Authentication


class LoginView(APIView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            # Generate or retrieve the token
            token, _ = Token.objects.get_or_create(user=user)
            return Response({"message": "Login successful.", "token": token.key}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SignupView(APIView):
     def post(self, request):
        serializer = SignupSerializer(data=request.data)
        if serializer.is_valid():
            user, school = serializer.save()
            return Response({
                "message": "Signup successful.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email
                },
                "school": {
                    "school_id": school.school_id,
                    "name": school.name
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AssignUserToSchoolView(APIView):
    def post(self, request):
        serializer = AssignUserToSchoolSerializer(data=request.data)
        if serializer.is_valid():
            user_school = serializer.save()
            return Response({
                "message": "User successfully assigned to the school.",
                "data": {
                    "id": user_school.id,
                    "user": user_school.user.username,
                    "school": user_school.school.name,
                    "role": user_school.role,
                    "date_joined": user_school.date_joined
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Admin Dashboard (summary data)
class AdminDashboardView(APIView):
    def get(self, request):
        data = {
            "total_students": Student.objects.count(),
            "total_teachers": Teacher.objects.count(),
            "total_classes": Classroom.objects.count(),
            "total_payments": Payment.objects.aggregate(total=Sum("amount"))["total"] or 0,
        }
        return Response(data, status=status.HTTP_200_OK)


# Payment Management
class PaymentManagementView(APIView):
    def get(self, request):
        payments = Payment.objects.all()
        serializer = PaymentSerializer(payments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


# Add Student
class AddStudentView(APIView):
    def post(self, request):
        serializer = StudentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Manage Students
class ManageStudentsView(APIView):
    def get(self, request):
        students = Student.objects.all()
        serializer = StudentSerializer(students, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, student_id):
        try:
            student = Student.objects.get(id=student_id)
            student.delete()
            return Response({"message": "Student deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
        except Student.DoesNotExist:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)


# Teacher Management
class TeacherManagementView(APIView):
    def get(self, request):
        teachers = Teacher.objects.all()
        serializer = TeacherSerializer(teachers, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = TeacherSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Class Management
class ClassManagementView(APIView):
    def get(self, request):
        classes = Classroom.objects.all()
        serializer = ClassroomSerializer(classes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ClassroomSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Announcements
class AnnouncementsView(APIView):
    def get(self, request):
        announcements = Announcement.objects.all()
        serializer = AnnouncementSerializer(announcements, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = AnnouncementSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Parent Dashboard (summary data)
class ParentDashboardView(APIView):
    def get(self, request):
        parent = Parent.objects.get(user=request.user)
        # Example dashboard data
        data = {
            "students": [{"id": student.id, "name": student.name} for student in parent.students.all()],
            "total_paid": Payment.objects.filter(parent=parent).aggregate(total_paid=Sum("amount"))["total_paid"] or 0,
        }
        return Response(data, status=status.HTTP_200_OK)


# Payment History
class PaymentHistoryView(APIView):
    def get(self, request):
        parent = Parent.objects.get(user=request.user)
        payments = Payment.objects.filter(parent=parent)
        serializer = PaymentSerializer(payments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


# Student Progress
class StudentProgressView(APIView):
    def get(self, request, student_id):
        try:
            student = Student.objects.get(
                id=student_id, parent__user=request.user)
            serializer = StudentProgressSerializer(student)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Student.DoesNotExist:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)


# Make Payment
class MakePaymentView(APIView):
    def post(self, request):
        serializer = PaymentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(parent=Parent.objects.get(user=request.user))
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Parent Profile
class ProfileView(APIView):
    def get(self, request):
        parent = Parent.objects.get(user=request.user)
        serializer = ParentProfileSerializer(parent)
        return Response(serializer.data, status=status.HTTP_200_OK)


# Communication
class CommunicationView(APIView):
    def get(self, request):
        parent = Parent.objects.get(user=request.user)
        communications = Communication.objects.filter(parent=parent)
        serializer = CommunicationSerializer(communications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class StatusCheckView(APIView):
    """
    View to check the status of the Smartskool apis.
    """
    def get(self, request, *args, **kwargs):
        return Response({"status": "Smartskool API is up and running"}, status=status.HTTP_200_OK)
