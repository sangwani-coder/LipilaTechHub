from rest_framework import serializers
from .models import Employee, Customer, Application, ContactMessage

class EmployeeSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    class Meta:
        model = Employee
        fields = ['id', 'role', 'system_role', 'email', 'date_added']

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = '__all__'

class ApplicationSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source='full_name')
    roleId = serializers.CharField(source='role_id')
    portfolioUrl = serializers.URLField(source='portfolio_url', required=False, allow_blank=True)
    githubUrl = serializers.URLField(source='github_url', required=False, allow_blank=True)
    coverLetter = serializers.CharField(source='cover_letter', required=False, allow_blank=True)
    dateSubmitted = serializers.CharField(source='date_submitted', required=False, allow_blank=True)

    class Meta:
        model = Application
        fields = [
            'id', 'fullName', 'email', 'roleId', 
            'portfolioUrl', 'githubUrl', 'coverLetter', 
            'status', 'dateSubmitted'
        ]

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = '__all__'