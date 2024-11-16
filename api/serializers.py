from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework import serializers
from .models import PaymentRequest, DisbursementRequest, PaymentRequest
from django.contrib.auth import get_user_model

User = settings.AUTH_USER_MODEL


class PaymentRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentRequest
        fields = '__all__'
        read_only_fields = ["status", "created_at", "updated_at", "user_reference_id"]



class DisbursementRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = DisbursementRequest
        fields = '__all__'
        read_only_fields = ["status", "created_at", "updated_at", "user_reference_id"]


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email")
        write_only_fields = ("password",)

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = get_user_model().objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user

