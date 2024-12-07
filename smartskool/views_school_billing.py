"""
These views handles school billing management.
Create invoices and view invoice status.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import (
    Payment, Student, Classroom, School)

from .serializers import PaymentSerializer, ClassPaymentSerializer
from django.http import Http404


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



# Payment Management
class PaymentManagementView(APIView):
    def get(self, request):
        payments = Payment.objects.all()
        serializer = PaymentSerializer(payments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
