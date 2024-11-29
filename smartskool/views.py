from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Payment, Student, Parent, Communication
from .serializers import (
    PaymentSerializer,
    StudentProgressSerializer,
    ParentProfileSerializer,
    CommunicationSerializer
)

# Parent Dashboard (summary data)
class ParentDashboardView(APIView):
    def get(self, request):
        parent = Parent.objects.get(user=request.user)
        # Example dashboard data
        data = {
            "students": [{"id": student.id, "name": student.name} for student in parent.students.all()],
            "total_paid": Payment.objects.filter(parent=parent).aggregate(total_paid=sum("amount"))["total_paid"] or 0,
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
            student = Student.objects.get(id=student_id, parent__user=request.user)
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
