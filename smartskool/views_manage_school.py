from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import Student, Classroom,School
from .serializers import StudentSerializer, ClassroomSerializer
from django.http import Http404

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