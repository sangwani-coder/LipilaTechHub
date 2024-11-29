from rest_framework import serializers
from .models import Payment, Student, Parent, Communication

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'amount', 'date', 'status', 'description']

class StudentProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ['id', 'name', 'progress']  # Include necessary progress-related fields

class ParentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Parent
        fields = ['id', 'name', 'email', 'phone']

class CommunicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Communication
        fields = ['id', 'title', 'message', 'date']
