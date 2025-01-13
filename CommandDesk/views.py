from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from lipila.models import Businesse
from .models import Bill
from .forms import BillForm
from .utils import total_amount_collected_for_user, total_withdrawn_for_user

from django.http import JsonResponse

@login_required
def create_bill_view(request):
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to create bills.')
        return redirect('dashboard')

    add_platforms = request.POST.get('add_platforms', 'true') == 'true'
    platform_fee = 10  # Default platform fee
    total_collections = 0
    processing_fee = 0
    total_bill = 0

    if request.method == 'POST':
        form = BillForm(request.POST)
        if form.is_valid():
            bill = form.save(commit=False)
            business = form.cleaned_data['business']
            total_collections = total_amount_collected_for_user(business.owner, 'all')
            processing_fee = float(total_collections) * 0.03

            if add_platforms:
                total_bill = processing_fee + platform_fee
            else:
                total_bill = processing_fee

            discount = form.cleaned_data.get('discount', 0)
            final_amount = total_bill - float(discount)

            # Save the bill
            bill.amount = final_amount
            bill.client = business.owner
            bill.platform_fee = platform_fee if add_platforms else 0
            bill.save()

            messages.success(request, 'Bill created successfully.')
            return redirect('bill_list')
    else:
        business_id = request.GET.get('business')
        initial_data = {}
        if business_id:
            business = Businesse.objects.filter(id=business_id).first()  # Replace with your model's query
            if business:
                total_collections = total_amount_collected_for_user(business.owner, 'all')
                processing_fee = float(total_collections) * 0.03
                total_bill = processing_fee + (platform_fee if add_platforms else 0)
                initial_data = {'amount': total_bill}

        form = BillForm(initial=initial_data)

    context = {
        'form': form,
        'total_collections': total_collections,
        'processing_fee': processing_fee,
        'platform_fee': platform_fee,
        'total_bill': total_bill,
        'add_platforms': add_platforms,
    }
    return render(request, 'lipila/bill_create.html', context)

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
    request.session.clear()
    return render(request, "lipila/make_payment.html")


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
