from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import Student, Classroom,School, SchoolTeacherSponsor
from .serializers import StudentSerializer, ClassroomSerializer, AssignUserToSchoolSerializer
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


class ManageStudentsView(APIView):
    def get(self, request, school_id):
        try:
            school = School.objects.get(school_id=school_id)
            students = Student.objects.filter(school=school.pk)
        except School.DoesNotExist:
            raise Http404

        response_data = [
            {
                "id": student.pk,
                "fullname": student.get_full_name(),
                "firstname": student.first_name,
                "lastname": student.last_name,
                "tuition": student.tuition_fee,
                "sex": student.sex,
                "classroom": f"{student.classroom.grade} {student.classroom.name}" if student.classroom else 'N/A',
                "sponsor": student.sponsor.user.username if student.sponsor else 'N/A',
                "dob": student.date_of_birth
            }
            for student in students
        ]

        return Response(response_data, status=status.HTTP_200_OK)

    def delete(self, request, student_id):
        try:
            student = Student.objects.get(id=student_id)
            student.delete()
            return Response({"message": "Student deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
        except Student.DoesNotExist:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, student_id):
        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            return Response({"error": "Student not found"}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        student.first_name = data.get("firstname", student.first_name)
        student.last_name = data.get("lastname", student.last_name)
        student.sex = data.get("sex", student.sex)
        student.date_of_birth = data.get("dob", student.date_of_birth)

        classroom_id = data.get("classroom")
        if classroom_id:
            try:
                classroom = Classroom.objects.get(id=classroom_id)
                student.classroom = classroom
            except Classroom.DoesNotExist:
                return Response({"error": "Classroom not found"}, status=status.HTTP_404_NOT_FOUND)

        sponsor_id = data.get("sponsor")
        if sponsor_id:
            try:
                sponsor = SchoolTeacherSponsor.objects.get(id=sponsor_id)
                student.sponsor = sponsor
            except SchoolTeacherSponsor.DoesNotExist:
                return Response({"error": "Sponsor not found"}, status=status.HTTP_404_NOT_FOUND)

        student.save()
        return Response({"message": "Student updated successfully"}, status=status.HTTP_200_OK)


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

        response_data = [
            {
                "name": classroom.name,
                "grade": classroom.grade,
                "tuition_fee": classroom.tuition_fee,
                "capacity": classroom.capacity,
                "teacher": classroom.teacher.user.get_full_name() if classroom.teacher else None,
                "enrolled": len(Student.objects.filter(classroom=classroom.pk)),
             }
            for classroom in classes
        ]
        return Response(response_data, status=status.HTTP_200_OK)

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
                    "tuition": classroom.tuition_fee
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserManagementView(APIView):
    def get_object(self, school_id, role):
        try:
            school = School.objects.get(school_id=school_id)
            return SchoolTeacherSponsor.objects.filter(school=school, role=role)
        except School.DoesNotExist:
            raise Http404

    def get(self, request, school_id, role):
        users = self.get_object(school_id, role)
        serializer = AssignUserToSchoolSerializer(users, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)