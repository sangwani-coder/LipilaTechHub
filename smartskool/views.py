from django.contrib.auth.models import User
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import (
    Payment, Student, Classroom, Announcement, Communication,
    School, UserSchool)
from .serializers import (
    PaymentSerializer,
    StudentProgressSerializer,
    CommunicationSerializer,
    CreateaSchoolSerializer, CreateUserSerializer
)

from .serializers import (
    AssignUserToSchoolSerializer,
    StudentSerializer, ClassPaymentSerializer,
    ClassroomSerializer, RootUserLoginSerializer
)
from django.db.models import Sum
from .serializers import LoginSerializer
from rest_framework.authtoken.models import Token  # Using DRF Token Authentication
from django.http import Http404

from .serializers import TransactionSerializer


class TransactionCreateView(APIView):
    def post(self, request):
        serializer = TransactionSerializer(data=request.data)
        if serializer.is_valid():
            transaction = serializer.save()
            return Response({
                "message": "Transaction created successfully.",
                "data": {
                    "id": transaction.id,
                    "amount": transaction.amount,
                    "reference": transaction.reference,
                    "date": transaction.get_formatted_date(),
                    "transaction_status": transaction.status,
                    "payment": {
                        "id": transaction.payment.payment_number,
                        "student": transaction.payment.student.get_full_student_name(),
                        "description": transaction.payment.description,
                        "amount_due": transaction.payment.amount_due - transaction.payment.total_paid,
                        "total_paid": transaction.payment.total_paid,
                        "status": transaction.payment.status,
                    }
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RootUserLoginView(APIView):
    def post(self, request):
        serializer = RootUserLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            school = serializer.validated_data['school']
            # Generate or retrieve the token
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                "message": "Admin login successful.",
                "token": token.key,
                "school_id": school.school_id,
                "school_name": school.school_name
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RegularUserLoginView(APIView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            # Generate or retrieve the token
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                "message": "Login successful.",
                "token": token.key,
                "role": UserSchool.objects.get(user=user).role,
                "school_id": UserSchool.objects.get(user=user).school.school_id,
                "school": UserSchool.objects.get(user=user).school.school_name
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SignupUserView(APIView):
    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        if serializer.is_valid():
            user, role = serializer.save()

            return Response({
                "message": f"{role.role} Signup successful.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "phone": role.phone,
                },
                "school": {
                    "school_id": role.school.school_id,
                    "name": role.school.school_name,
                    "address": role.school.school_address
                }
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SignupSchoolView(APIView):
    def post(self, request):
        serializer = CreateaSchoolSerializer(data=request.data)
        if serializer.is_valid():
            user, school = serializer.save()
            return Response({
                "message": "School Signup successful.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                },
                "school": {
                    "school_id": school.school_id,
                    "phone": school.school_phone,
                    "address": school.school_address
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


class AdminDashboardView(APIView):
    def get(self, request):
        data = {
            "total_students": Student.objects.count(),
            "total_teachers": UserSchool.objects.count(school=request.user),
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
        serializer = StudentSerializer(
            data=request.data, context={'request': request})
        if serializer.is_valid():
            student = serializer.save()
            return Response({
                "message": "Student created successfully.",
                "data": {
                    "id": student.id,
                    "full_name": student.get_full_student_name(),
                    "sex": student.sex,
                    "date_of_birth": student.date_of_birth,
                    "school": student.school.school_name,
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


# Sponsor Dashboard (summary data)
class SponsorDashboardView(APIView):
    def get(self, request):
        sponsor = UserSchool.objects.get(user=request.user)
        # Example dashboard data
        data = {
            "students": [{"id": student.id, "name": student.name} for student in sponsor.students.all()],
            "total_paid": Payment.objects.filter(sponsor=sponsor).aggregate(total_paid=Sum("amount"))["total_paid"] or 0,
        }
        return Response(data, status=status.HTTP_200_OK)


class CreateClassPaymentsView(APIView):
    def post(self, request):
        serializer = ClassPaymentSerializer(data=request.data)
        if serializer.is_valid():
            validated_data = serializer.validated_data
            class_id = validated_data['class_id']
            amount = validated_data['amount']
            purpose = validated_data.get('purpose', "General Payment")
            term = validated_data.get('term', "")
            description = validated_data.get('description', "")

            # Validate classroom
            try:
                Classroom.objects.get(id=class_id)
            except Classroom.DoesNotExist:
                return Response({"error": "Class not found."}, status=status.HTTP_404_NOT_FOUND)

            # Retrieve all students in the class
            try:
                students = Student.objects.filter(classroom__id=class_id)
            except Classroom.DoesNotExist:
                return Response({"error": "Class not found."}, status=status.HTTP_404_NOT_FOUND)

            if not students.exists():
                return Response({"error": "No students found in the specified class."}, status=status.HTTP_400_BAD_REQUEST)

            # Create payments for all students
            payments = []
            for student in students:
                payment = Payment.objects.create(
                    student=student,
                    school=student.school,
                    amount_due=amount,
                    purpose=purpose,
                    term=term,
                    description=description,
                )
                payments.append({
                    "id": payment.payment_number,
                    "student": student.get_full_student_name(),
                    "amount": payment.amount_due,
                    "date": payment.created_at,
                    "status": payment.status,
                    "purpose": payment.purpose,
                    "term": payment.term,
                    "description": payment.description,
                })

            return Response({
                "message": "Payments created successfully for all students in the class.",
                "payments": payments
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CreatePaymentView(APIView):
    def post(self, request):
        serializer = PaymentSerializer(data=request.data)
        if serializer.is_valid():
            payment = serializer.save()
            return Response({
                "message": "Payment created successfully.",
                "data": {
                    "id": payment.id,
                    "school": payment.school.school_name,
                    "student": payment.student.get_full_student_name(),
                    "amount": payment.amount_due,
                    "date": payment.created_at,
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


# Communication
class CommunicationView(APIView):
    def get(self, request):
        sponsor = UserSchool.objects.get(user=request.user, role="sponsor")
        communications = Communication.objects.filter(sponsor=sponsor)
        serializer = CommunicationSerializer(communications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class StatusCheckView(APIView):
    """
    View to check the status of the Smartskool apis.
    """

    def get(self, request, *args, **kwargs):
        return Response({"status": "Smartskool API is up and running"}, status=status.HTTP_200_OK)
