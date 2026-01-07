
from django.contrib import admin
from .models import Employee, Customer, Application, ContactMessage, JobPosition
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings


# Basic registration
admin.site.register(Customer)
admin.site.register(ContactMessage)

# Custom admin action for Application
@admin.action(description="Send challenge email to selected applicants")
def send_challenge_email(modeladmin, request, queryset):
    for application in queryset:
        if application.challenge_email_sent:
            continue  # Skip if already sent
        context = {
            'name': application.full_name,
            'job_title': application.job_position.title,
            'submission_form': getattr(application, 'submission_form_url', 'https://example.com/submission'),
            'google_assignment_details': getattr(application, 'assignment_details_url', 'https://example.com/assignment'),
        }
        subject = f"Next Steps: Challenge for {application.job_position.title}"
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@lipila.com')
        to_email = [application.email]
        html_content = render_to_string('emails/challenge.html', context)
        msg = EmailMultiAlternatives(subject, html_content, from_email, to_email)
        msg.attach_alternative(html_content, "text/html")
        msg.send()
        application.challenge_email_sent = True
        application.save(update_fields=["challenge_email_sent"])

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "job_position", "status", "date_submitted", "challenge_email_sent")
    actions = [send_challenge_email]

# Custom registration for Employee to show more info in the list view
@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('get_email', 'role', 'system_role', 'date_added')
    search_fields = ('user__email', 'role')

    def get_email(self, obj):
        return obj.user.email
    get_email.short_description = 'Email'


@admin.register(JobPosition)
class JobPositionAdmin(admin.ModelAdmin):
    # Columns shown in the list
    list_display = ('title', 'department', 'job_type', 'is_active', 'created_at', 'closing_at')
    
    # This creates the "toggle" effect in the list view
    list_editable = ('is_active',)
    
    # Sidebar filters
    list_filter = ('is_active', 'department', 'job_type')
    
    # Search box
    search_fields = ('title', 'department')

    def application_count(self, obj):
        return obj.applications.count()
    application_count.short_description = 'Applicants'