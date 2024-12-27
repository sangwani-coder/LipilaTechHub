from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from smartskool.models import (
    SchoolTeacherSponsor)
from .serializers import (
    CreateaSchoolSerializer, CreateUserSerializer,
    AssignUserToSchoolSerializer, RootUserLoginSerializer
)

from .serializers import LoginSerializer
from rest_framework.authtoken.models import Token
from django.contrib.auth import logout
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication


class LogoutView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            # Retrieve and delete the user's token
            token = Token.objects.get(user=request.user)
            token.delete()
            return Response({"message": "Logout successful."}, status=status.HTTP_200_OK)
        except Token.DoesNotExist:
            return Response({"error": "Token not found."}, status=status.HTTP_400_BAD_REQUEST)



class IsAuthenticatedView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Returns a simple message if the user is authenticated.
        """
        response_data = {
            "message": "Authenticated",
            "username": f"{request.user}"
            }
        return Response(response_data, status=status.HTTP_200_OK)
    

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
                "userId": SchoolTeacherSponsor.objects.get(user=user).user.pk,
                "fullname": SchoolTeacherSponsor.objects.get(user=user).user.username,
                "userRole": SchoolTeacherSponsor.objects.get(user=user).role,
                "school_id": SchoolTeacherSponsor.objects.get(user=user).school.school_id,
                "school_name": SchoolTeacherSponsor.objects.get(user=user).school.school_name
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
