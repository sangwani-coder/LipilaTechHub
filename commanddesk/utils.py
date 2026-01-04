from django.core.mail import send_mail
from django.template.loader import render_to_string

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

def send_application_confirmation(application):
    subject = f"Application Received: {application.job_position.title}"
    
    context = {
        'name': application.full_name,
        'job_title': application.job_position.title
    }
    
    # Render the professional HTML version
    html_message = render_to_string('emails/confirmation.html', context)
    
    # Create the plain-text version for the 'message' parameter
    # Option A: Strip tags from the HTML (easiest)
    plain_message = strip_tags(html_message)
    
    # Manual text (cleaner look for text-only clients)
    # plain_message = f"Hi {application.full_name}, thank you for applying for the {application.job_position.title} position at Lipila. We have received your application and are currently reviewing it."

    send_mail(
        subject=subject,
        message=plain_message,      # <--- Plain text version goes here
        from_email='lipila.info@gmail.com',
        recipient_list=[application.email],
        html_message=html_message,  # <--- HTML version goes here
        fail_silently=False,
    )