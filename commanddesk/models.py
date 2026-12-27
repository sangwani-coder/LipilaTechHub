from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Employee(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=100)  # Job Title
    system_role = models.CharField(
        max_length=20, choices=[("admin", "Admin"), ("viewer", "Viewer")]
    )
    date_added = models.DateTimeField(auto_now_add=True)


class Customer(models.Model):
    name = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    email = models.EmailField()
    status = models.CharField(max_length=20, default="lead")


class JobPosition(models.Model):
    title = models.CharField(max_length=255)
    department = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    job_type = models.CharField(
        max_length=100
    )  # 'type' is a reserved keyword in Python
    commitment = models.CharField(max_length=100)
    start_date = models.CharField(max_length=100)
    compensation = models.CharField(max_length=100)

    # Store lists as JSON
    technologies = models.JSONField(default=list, blank=True, null=True)
    requirements = models.JSONField(default=list)
    responsibilities = models.JSONField(default=list)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    closing_at = models.DateTimeField(auto_now_add=True)
    # Add urls for application submission and assignment details
    submission_form_url = models.URLField(max_length=500, blank=True, null=True)
    assignment_details_url = models.URLField(max_length=500, blank=True, null=True)

    def activate(self):
        self.is_active = True
        self.save(update_fields=["is_active"])

    def deactivate(self):
        self.is_active = False
        self.save(update_fields=["is_active"])

    def __str__(self):
        return self.title


class Application(models.Model):
    # Mapping to 'fullName'
    full_name = models.CharField(max_length=255)
    email = models.EmailField()
    # Mapping to 'roleId' (The specific job they applied for)
    job_position = models.ForeignKey(
        "JobPosition", on_delete=models.CASCADE, related_name="applications"
    )
    # Optional fields (blank=True, null=True)
    portfolio_url = models.URLField(max_length=500, blank=True, null=True)
    github_url = models.URLField(max_length=500, blank=True, null=True)
    cover_letter = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        default="pending",
        choices=[
            ("pending", "Pending"),
            ("reviewed", "Reviewed"),
            ("accepted", "Accepted"),
            ("rejected", "Rejected"),
        ],
    )
    date_submitted = models.DateTimeField(auto_now_add=True)

    # Track if challenge email was sent
    challenge_email_sent = models.BooleanField(default=False)
    challenge_sent_at = models.DateTimeField(blank=True, null=True)
    challenge_submitted = models.BooleanField(default=False)
    interview_date = models.DateTimeField(blank=True, null=True)
    interview_notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.full_name} - {self.job_position}"


class ContactMessage(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField()
    subject = models.CharField(max_length=255, blank=True, default="")
    message = models.TextField()
    status = models.CharField(max_length=20, default="new")
    date_sent = models.DateTimeField(auto_now_add=True)

    def get_reply_subject(self):
        return self.subject.strip() or "Re: Your message to Lipila Technologies"
