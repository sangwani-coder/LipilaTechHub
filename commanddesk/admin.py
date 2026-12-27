from django.contrib import admin
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMultiAlternatives
from django.http import Http404
from django.shortcuts import redirect
from django.template.loader import render_to_string
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
from urllib.parse import quote, urlencode

from .forms import ContactMessageReplyForm
from .models import Employee, Customer, Application, ContactMessage, JobPosition

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "email", "status")
    list_filter = ("status",)
    search_fields = ("name", "company", "email")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    change_form_template = "admin/commanddesk/contactmessage/change_form.html"
    reply_template = "admin/commanddesk/contactmessage/reply.html"

    list_display = ("name", "email", "subject", "status", "date_sent")
    list_filter = ("status", "date_sent")
    search_fields = ("name", "email", "subject", "message")

    def get_urls(self):
        custom_urls = [
            path(
                "<path:object_id>/reply/",
                self.admin_site.admin_view(self.reply_view),
                name="commanddesk_contactmessage_reply",
            )
        ]
        return custom_urls + super().get_urls()

    def reply_view(self, request, object_id):
        contact_message = self.get_object(request, object_id)
        if contact_message is None:
            raise Http404("Contact message not found.")
        if not self.has_change_permission(request, contact_message):
            raise PermissionDenied

        mailto_url = None
        if request.method == "POST":
            form = ContactMessageReplyForm(request.POST)
            if form.is_valid():
                recipient = form.cleaned_data["recipient"]
                subject = form.cleaned_data["subject"]
                body = form.cleaned_data["body"]
                if request.POST.get("action") == "mailto":
                    mailto_url = self._mailto_url(recipient, subject, body)
                else:
                    if self._send_reply(contact_message, recipient, subject, body):
                        self.message_user(request, "Reply sent successfully.")
                        return redirect(
                            reverse(
                                "admin:commanddesk_contactmessage_change",
                                args=[contact_message.pk],
                            )
                        )
                    form.add_error(
                        None, "The email backend could not send the reply."
                    )
        else:
            form = ContactMessageReplyForm(
                initial={
                    "recipient": contact_message.email,
                    "subject": contact_message.get_reply_subject(),
                }
            )

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": contact_message,
            "title": f"Reply to {contact_message.name}",
            "form": form,
            "mailto_url": mailto_url,
        }
        return TemplateResponse(request, self.reply_template, context)

    @staticmethod
    def _mailto_url(recipient, subject, body):
        query = urlencode(
            {"subject": subject, "body": body},
            quote_via=quote,
            safe="",
        )
        return f"mailto:{quote(recipient, safe='@')}?{query}"

    @staticmethod
    def _send_reply(contact_message, recipient, subject, body):
        html_message = render_to_string(
            "emails/contact_message_reply.html",
            {
                "recipient_name": contact_message.name,
                "reply_body": body,
            },
        )
        plain_message = (
            f"Hello {contact_message.name},\n\n{body}\n\n"
            "Best regards,\nThe Lipila Technologies Team"
        )
        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL or "no-reply@lipila.com",
            to=[recipient],
        )
        email.attach_alternative(html_message, "text/html")
        return email.send(fail_silently=False) == 1


# Custom admin action for Application
@admin.action(description="Send challenge email to selected applicants")
def send_challenge_email(modeladmin, request, queryset):
    for app in queryset:
        if app.challenge_email_sent:
            messages.info(
                request,
                f"Challenge email already sent to {app.full_name} ({app.email})",
            )
            continue  # Skip if already sent
        if app.status == "pending":
            messages.warning(
                request, f"Application {app.full_name} ({app.email}) is NOT verified."
            )
            continue  # Skip is application is not reviewed
        context = {
            "name": app.full_name,
            "job_title": app.job_position.title,
            "submission_form": getattr(
                app.job_position, "submission_form_url", "Not available"
            ),
            "google_assignment_details": getattr(
                app.job_position, "assignment_details_url", "Not available"
            ),
        }
        subject = f"Next Steps: Challenge for {app.job_position.title}"
        from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@lipila.com")
        to_email = [app.email]
        html_content = render_to_string("emails/challenge.html", context)
        msg = EmailMultiAlternatives(subject, html_content, from_email, to_email)
        msg.attach_alternative(html_content, "text/html")
        msg.send()
        app.challenge_email_sent = True
        app.save(update_fields=["challenge_email_sent"])
        messages.success(
            request, f"Challenge email sent to {app.full_name} ({app.email})"
        )


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "email",
        "job_position",
        "status",
        "date_submitted",
        "challenge_email_sent",
    )
    actions = [send_challenge_email]


# Custom registration for Employee to show more info in the list view
@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("get_email", "role", "system_role", "date_added")
    search_fields = ("user__email", "role")

    def get_email(self, obj):
        return obj.user.email

    get_email.short_description = "Email"


@admin.action(description="Activate selected job positions")
def activate_job_positions(modeladmin, request, queryset):
    selected_count = queryset.count()
    for job_position in queryset:
        job_position.activate()
    modeladmin.message_user(request, f"Activated {selected_count} job position(s).")


@admin.action(description="Deactivate selected job positions")
def deactivate_job_positions(modeladmin, request, queryset):
    selected_count = queryset.count()
    for job_position in queryset:
        job_position.deactivate()
    modeladmin.message_user(request, f"Deactivated {selected_count} job position(s).")


@admin.register(JobPosition)
class JobPositionAdmin(admin.ModelAdmin):
    actions = [activate_job_positions, deactivate_job_positions]

    # Columns shown in the list
    list_display = (
        "title",
        "department",
        "job_type",
        "is_active",
        "created_at",
        "assignment_link",
        "submission_form_link",
    )

    # This creates the "toggle" effect in the list view
    list_editable = ("is_active",)

    # Sidebar filters
    list_filter = ("is_active", "department", "job_type")

    # Search box
    search_fields = ("title", "department")

    def application_count(self, obj):
        return obj.applications.count()

    application_count.short_description = "Applicants"

    @admin.display(description="Assignment Link")
    def assignment_link(self, obj):
        if obj.assignment_details_url:
            # Use format_html for security (prevents XSS)
            return format_html("<a href='{url}' target='_blank'>Assignment Link</a>", url=obj.assignment_details_url)
        return "N/A"

    @admin.display(description="Submission Form Link")
    def submission_form_link(self, obj):
        if obj.submission_form_url:
            # Use format_html for security (prevents XSS)
            return format_html("<a href='{url}' target='_blank'>Submission Link</a>", url=obj.submission_form_url)
        return "N/A"
