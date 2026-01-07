from rest_framework import serializers
from .models import Employee, Customer, Application, ContactMessage, JobPosition


class JobPositionSerializer(serializers.ModelSerializer):
    # Mapping camelCase frontend names to snake_case backend names
    type = serializers.CharField(source="job_type")
    startDate = serializers.CharField(source="start_date")
    closingDate = serializers.CharField(source="closing_at")

    class Meta:
        model = JobPosition
        fields = [
            "id",
            "title",
            "department",
            "location",
            "type",
            "commitment",
            "startDate",
            "compensation",
            "closingDate",
            "technologies",
            "requirements",
            "responsibilities",
        ]


class EmployeeSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Employee
        fields = ["id", "role", "system_role", "email", "date_added"]


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = "__all__"


class ApplicationSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    roleId = serializers.PrimaryKeyRelatedField(
        source="job_position", queryset=JobPosition.objects.all()
    )
    portfolioUrl = serializers.URLField(
        source="portfolio_url", required=False, allow_blank=True
    )
    githubUrl = serializers.URLField(
        source="github_url", required=False, allow_blank=True
    )
    jobTitle = serializers.CharField(source="job_position.title", read_only=True)
    coverLetter = serializers.CharField(
        source="cover_letter", required=False, allow_blank=True
    )
    dateSubmitted = serializers.CharField(
        source="date_submitted", required=False, allow_blank=True
    )

    class Meta:
        model = Application
        fields = [
            "id",
            "fullName",
            "email",
            "roleId",
            "portfolioUrl",
            "githubUrl",
            "coverLetter",
            "status",
            "dateSubmitted",
            "jobTitle",
        ]


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = "__all__"
