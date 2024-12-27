from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import (
    Payment, Student, Classroom, Communication, School,
    SchoolTeacherSponsor)
from .serializers import (
    StudentProgressSerializer,
    CommunicationSerializer,
)
from django.db.models import Sum
from django.http import Http404
from CommandDesk.utils import total_amount_collected_for_user
from .utils import calculate_total_outstanding_amount


class AdminDashboardView(APIView):
    def get_object(self, school_id):
        try:
            return School.objects.get(school_id=school_id)
        except School.DoesNotExist:
            raise Http404
        
    def get(self, request, school_id):
        school = self.get_object(school_id)
        students = Student.objects.filter(school=school)
        teachers = SchoolTeacherSponsor.objects.filter(school=school, role="teacher")
        sponsors = SchoolTeacherSponsor.objects.filter(school=school, role="sponsor")
        classrooms = Classroom.objects.filter(school=school)
       
        total_outstanding_amount = calculate_total_outstanding_amount(school)
        
        received_payments = total_amount_collected_for_user(school.owner, 'all')
        data = {
            "students": len(students),
            "teachers": len(teachers),
            "sponsors": len(sponsors),
            "classrooms": len(classrooms),
            "outstandingPayments": total_outstanding_amount,
            "receivedPayments": received_payments,
        }
        return Response(data, status=status.HTTP_200_OK)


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
        return Response({"status": "Smartskool API is up and running!"}, status=status.HTTP_200_OK)
