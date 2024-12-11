from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import (
    Payment, Student, Classroom, Communication,
    SchoolTeacherSponsor)
from .serializers import (
    StudentProgressSerializer,
    CommunicationSerializer,
)
from django.db.models import Sum


class AdminDashboardView(APIView):
    def get(self, request):
        data = {
            "total_students": Student.objects.count(),
            "total_teachers": SchoolTeacherSponsor.objects.count(school=request.user.school),
            "total_classes": Classroom.objects.count(),
            "total_payments": Payment.objects.aggregate(total=Sum("amount"))["total"] or 0,
        }
        return Response(data, status=status.HTTP_200_OK)

# Sponsor Dashboard (summary data)


class SponsorDashboardView(APIView):
    def get(self, request):
        sponsor = SchoolTeacherSponsor.objects.get(user=request.user)
        # Example dashboard data
        data = {
            "students": [{"id": student.id, "name": student.name} for student in sponsor.students.all()],
            "total_paid": Payment.objects.filter(sponsor=sponsor).aggregate(total_paid=Sum("amount"))["total_paid"] or 0,
        }
        return Response(data, status=status.HTTP_200_OK)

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
        sponsor = SchoolTeacherSponsor.objects.get(user=request.user, role="sponsor")
        communications = Communication.objects.filter(sponsor=sponsor)
        serializer = CommunicationSerializer(communications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class StatusCheckView(APIView):
    """
    View to check the status of the Smartskool apis.
    """

    def get(self, request, *args, **kwargs):
        return Response({"status": "Smartskool API is up and running"}, status=status.HTTP_200_OK)
