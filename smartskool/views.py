from django.contrib.auth.models import User
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import (
    Payment, Student, Teacher, Classroom, Announcement, Communication,
    Sponsor, School, SponsorSchool)
from .serializers import (
    PaymentSerializer,
    StudentProgressSerializer,
    SponsorSerializer,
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
from .serializers import SignupSerializer, LoginSerializer, AssignSponsorToSchoolSerializer
from rest_framework.authtoken.models import Token  # Using DRF Token Authentication
from django.http import Http404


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
            user, user_category = serializer.save()

            if isinstance(user_category, School):
                return Response({
                    "message": "Signup successful.",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email
                    },
                    "school": {
                        "school_id": user_category.school_id,
                        "name": user_category.name,
                        "phone": user_category.phone,
                        "address": user_category.address
                    }
                }, status=status.HTTP_201_CREATED)

            elif isinstance(user_category, Sponsor):
                return Response({
                    "message": "Signup successful.",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                    },
                    "sponsor": {
                        "sponsor_id": user_category.id,
                        "phone": user_category.phone,
                        "address": user_category.address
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


class AssignSponsorToSchoolView(APIView):
    def post(self, request):
        serializer = AssignSponsorToSchoolSerializer(data=request.data)
        if serializer.is_valid():
            user_school = serializer.save()
            return Response({
                "message": "Sponsor successfully assigned to the school.",
                "data": {
                    "id": user_school.id,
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
        serializer = StudentSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            student = serializer.save()
            return Response({
                "message": "Student created successfully.",
                "data": {
                    "id": student.id,
                    "full_name": student.get_full_student_name(),
                    "sex": student.sex,
                    "date_of_birth": student.date_of_birth,
                    "school": student.school.name,
                    "sponsor": student.sponsor.user.username if student.sponsor else "Self-sponsored",
                    "classroom": student.classroom.name if student.classroom else None
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Manage Students
class ManageStudentsView(APIView):
    def get(self, request, school_id):
        try:
            school = School.objects.get(school_id=school_id)
            students = Student.objects.filter(school=school.pk)
        except School.DoesNotExist:
            raise Http404

        serializer = StudentSerializer(students, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, student_id):
        try:
            student = Student.objects.get(id=student_id)
            student.delete()
            return Response({"message": "Student deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
        except Student.DoesNotExist:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)


class ManageSponsorView(APIView):
    def get_object(self, school_id):
        try:
            school = School.objects.get(school_id=school_id)
            return SponsorSchool.objects.filter(school=school)
        except School.DoesNotExist:
            raise Http404

    def get(self, request, school_id):
        sponsors = self.get_object(school_id)
        serializer = AssignSponsorToSchoolSerializer(sponsors, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ManageSponsorDetail(APIView):
    def get_object(self, pk):
        try:
            return Sponsor.objects.get(pk=pk)
        except Sponsor.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        sponsor = self.get_object(pk)
        return Response({
            "name": sponsor.user.get_full_name(),
            "address": sponsor.address,
            "phone": sponsor.phone,
            "email": sponsor.user.email,
            "user_id": sponsor.user.id,
            "username": sponsor.user.username
        }, status=status.HTTP_200_OK)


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
class ClassManagementDetail(APIView):
    def put(self, request, pk):
        try:
            classroom = Classroom.objects.get(pk=pk)
        except Classroom.DoesNotExist:
            return Response({"detail": "Classroom not found."}, status=404)

        serializer = ClassroomSerializer(classroom, data=request.data)
        if serializer.is_valid():
            updated_classroom = serializer.save()  # Calls `update` method
            return Response(ClassroomSerializer(updated_classroom).data)
        return Response(serializer.errors, status=400)


class ClassManagementView(APIView):
    def get_object(self, school_id):
        try:
            school = School.objects.get(school_id=school_id)
            return Classroom.objects.filter(school=school)
        except School.DoesNotExist:
            raise Http404

    def get(self, request, school_id):
        classes = self.get_object(school_id)
        serializer = ClassroomSerializer(classes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, school_id):
        data = request.data
        data['school_id'] = school_id
        serializer = ClassroomSerializer(data=data)
        if serializer.is_valid():
            classroom = serializer.save()
            return Response({
                "message": "Class added successfully.",
                "classroom": {
                    "id": classroom.id,
                    "name": classroom.name,
                    "grade": classroom.grade,
                }
            }, status=status.HTTP_201_CREATED)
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


# Sponsor Dashboard (summary data)
class SponsorDashboardView(APIView):
    def get(self, request):
        sponsor = Sponsor.objects.get(user=request.user)
        # Example dashboard data
        data = {
            "students": [{"id": student.id, "name": student.name} for student in sponsor.students.all()],
            "total_paid": Payment.objects.filter(sponsor=sponsor).aggregate(total_paid=Sum("amount"))["total_paid"] or 0,
        }
        return Response(data, status=status.HTTP_200_OK)


class CreatePaymentView(APIView):
    def post(self, request):
        serializer = PaymentSerializer(data=request.data)
        if serializer.is_valid():
            payment = serializer.save()
            return Response({
                "message": "Payment created successfully.",
                "data": {
                    "id": payment.id,
                    "school": payment.school.name,
                    "student": payment.student.get_full_student_name(),
                    "amount": payment.amount,
                    "date": payment.date,
                    "status": payment.status,
                    "purpose": payment.purpose,
                    "term": payment.term,
                    "description": payment.description,
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ListPaymentsView(APIView):
    def get_object(self, school_id):
        try:
            school = School.objects.get(school_id=school_id)
            return Payment.objects.filter(school=school)
        except School.DoesNotExist:
            raise Http404
        
    def get(self, request, school_id):
        payments = self.get_object(school_id)
        serializer = PaymentSerializer(payments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

# Student Progress
class StudentProgressView(APIView):
    def get(self, request, student_id):
        try:
            student = Student.objects.get(
                id=student_id, sponsor__user=request.user)
            serializer = StudentProgressSerializer(student)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Student.DoesNotExist:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)


# Sponsor Profile
class ProfileView(APIView):
    def get(self, request):
        sponsor = Sponsor.objects.get(user=request.user)
        serializer = SponsorProfileSerializer(sponsor)
        return Response(serializer.data, status=status.HTTP_200_OK)


# Communication
class CommunicationView(APIView):
    def get(self, request):
        sponsor = Sponsor.objects.get(user=request.user)
        communications = Communication.objects.filter(sponsor=sponsor)
        serializer = CommunicationSerializer(communications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class StatusCheckView(APIView):
    """
    View to check the status of the Smartskool apis.
    """

    def get(self, request, *args, **kwargs):
        return Response({"status": "Smartskool API is up and running"}, status=status.HTTP_200_OK)
