from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings

from .models import Bill
from .forms import BillForm

@login_required
def create_bill_view(request):
    if request.method == 'POST':
        form = BillForm(request.POST)
        if form.is_valid():
            bill = form.save(commit=False)
            bill.client = request.user
            bill.save()
            messages.success(request, 'Bill created successfully.')
            return redirect('bill_list')
    else:
        form = BillForm()
    return render(request, 'lipila/bill_create.html', {'form': form})


@login_required
def bill_list_view(request):
    bills = Bill.objects.filter(client=request.user).order_by('-created_at')
    return render(request, 'lipila/bill_list.html', {'bills': bills})

@login_required
def bill_detail_view(request, reference):
    bill = get_object_or_404(Bill, reference=reference, client=request.user)
    return render(request, 'lipila/bill_detail.html', {'bill': bill})


def contact_us_view(request):
    if request.method == "POST":
        name = request.POST.get("name")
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
