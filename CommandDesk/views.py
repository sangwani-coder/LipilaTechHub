from django.shortcuts import render
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings

def contact_us_view(request):
    if request.method == "POST":
        name = request.POST.get("business_name")
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        # Prepare email content
        email_subject = f"New Inquiry about {subject.capitalize()} from {name}"
        email_body = f"Name: {name}\nEmail: {email}\nSubject: {subject}\n\nMessage:\n{message}"
        sender_email = settings.DEFAULT_FROM_EMAIL
        recipient_emails = ['info@lipila.tech', 'zyambopeter1@gmail.com']

        # Send email
        send_mail(
            email_subject,
            email_body,
            sender_email,
            recipient_emails,
            fail_silently=False,
        )

        messages.success(
            request, "Thank you for reaching out. We will respond to your inquiry soon.")
        return redirect("contact_us")

    return render(request, "commanddesk/contact_us.html")


def index(request):
    return render(request, "commanddesk/index.html")


def about(request):
    return render(request, "commanddesk/about.html")


def lipila(request):
    return render(request, "commanddesk/lipila.html")


def luso(request):
    return render(request, "commanddesk/luso.html")


def smartskool(request):
    return render(request, "commanddesk/smartskool.html")


def business(request):
    return render(request, "commanddesk/business.html")
