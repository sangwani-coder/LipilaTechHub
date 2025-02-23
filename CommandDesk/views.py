from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.contenttypes.models import ContentType
from django.http import Http404
from django.forms import formset_factory
from django.core.paginator import Paginator
from django.utils import timezone

from CommandDesk.decorators import custom_login_required
from api.utils import generate_reference
from lipila.utils import get_bill_to_object, get_user_business
from .models import Bill, Invoice, InvoiceItem, Transaction, Businesse, Customer, Quote
from .forms import BillForm, InvoiceForm, CustomerForm, InvoiceItemForm, QuoteForm
from .utils import total_amount_collected_for_user, create_transaction, calculate_vat

now = timezone.localtime(timezone.now())
InvoiceItemFormSet = formset_factory(InvoiceItemForm, extra=1)

@custom_login_required
def admin_dashboard_view(request):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")

    # Get transactions (Collections, Withdrawals)
    transactions_list = Transaction.objects.filter(owner=request.user).order_by("-created_at")
    paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)
    context = {
        "transactions": transactions,
    }
    return render(request, "commanddesk/dashboard.html", context)


# Billing Views
@custom_login_required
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
    return render(request, 'commanddesk/bill_create.html', context)

@custom_login_required
def bill_list_view(request):
    bills = Bill.objects.filter(client=request.user).order_by('-created_at')
    return render(request, 'commanddesk/bill_list.html', {'bills': bills})

@custom_login_required
def bill_detail_view(request, reference):
    bill = get_object_or_404(Bill, reference=reference, client=request.user)
    return render(request, 'commanddesk/bill_detail.html', {'bill': bill})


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
    return render(request, "index.html")

def about(request):
    return render(request, "commanddesk/about.html")

# Customer views
@custom_login_required
def customer_detail(request, id):
    customer = get_object_or_404(Customer, id=id)
    return render(request, "commanddesk/customer_detail.html", {"customer": customer})  

@custom_login_required
def customers_create(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.business = Businesse.objects.get(owner=request.user)
            customer.save()
            messages.success(request, "Customer created successfully.")
            return redirect("customers_list")
    else:
        form = CustomerForm()
    return render(request, "commanddesk/customer_add.html", {"form": form})

@custom_login_required
def customer_edit(request, id):
    customer = get_object_or_404(Customer, id=id)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, "Customer updated successfully.")
            return redirect("customers_list")
    else:
        form = CustomerForm(instance=customer)
    return render(request, "commanddesk/customer_edit.html", {"form": form})

@custom_login_required
def customers_list(request):
    if request.user.is_staff:
        customers = Businesse.objects.all().order_by('-created_at')
    else:
        business = get_object_or_404(Businesse, owner=request.user)
        customers = Customer.objects.filter(business=business).order_by('-created_at')
    context = {
        "customers": customers,
    }
    return render(request, "commanddesk/customers_list.html", context)

# Accounts views
def accounts_reports_view(request):
    return render(request, 'accounts/reports.html')

# Invoice Views

@custom_login_required
def invoice_bill_to(request, bill_to_id):
    try:
        customer = get_bill_to_object(bill_to_id)
    except Http404:
        messages.error(request, "Invalid Customer ID provided.")
        return redirect("invoice_list", 'invoices' )
    InvoiceItemFormSet = formset_factory(InvoiceItemForm, extra=1)
    if request.method == "POST":
        print('data submitted')
        print(request.POST)
        formset = InvoiceItemFormSet(request.POST, prefix='form')
        if formset.is_valid():
            name = request.POST.get("name")
            due_date = request.POST.get("due_date")
            invoice = Invoice.objects.create(
                name=name,
                created_by=request.user,
                customer=customer,
                due_date=due_date,
            )
            content_type = ContentType.objects.get_for_model(Invoice)

            for form in formset:
                if form.cleaned_data:
                    InvoiceItem.objects.create(
                        content_type=content_type,
                        object_id=invoice.id,
                        name=form.cleaned_data['name'],
                        description=form.cleaned_data['description'],
                        quantity=form.cleaned_data['quantity'],
                        unit_price=form.cleaned_data['unit_price'],
                    )

            messages.success(request, "Invoice created successfully.")
            return redirect("invoice_detail", invoice.id)
        else:
            formset = InvoiceItemFormSet(prefix='form')
            item_form = InvoiceItemForm()
            messages.error(request, f"Please correct the errors below. {formset.errors}")
            return render(request, "commanddesk/invoice_create.html", {
                "item_form": item_form,
                'bill_to': customer,
                'formset': formset,
            })
    else:
        formset = InvoiceItemFormSet(prefix='form')
        item_form = InvoiceItemForm()

        return render(request, "commanddesk/invoice_create.html", {
            "item_form": item_form,
            'bill_to': customer,
            'formset': formset,
        })

@custom_login_required
def invoice_list_view(request, invoice_type):
    """
    List all invoices/quotations created by the authenticated user.

    Args:
        invoice_type (str): The type of invoice to list. Can be either 'invoice' or 'quotation'.
    """
    quotes = Quote.objects.filter(created_by=request.user).order_by('-created_at')
    invoices = Invoice.objects.filter(created_by=request.user).order_by('-created_at')

    # add invoice paginators
    invoice_paginator = Paginator(invoices, 10)
    page_number = request.GET.get('page')
    invoices = invoice_paginator.get_page(page_number)
    # add quote paginator
    quote_paginator = Paginator(quotes, 10)
    quotes = quote_paginator.get_page(page_number)


    context = {
        "invoices": invoices,
        "quotes": quotes,
        "invoice_type": invoice_type,
    }
    return render(request, "commanddesk/invoice_list.html", context)
    

@custom_login_required
def invoice_detail(request, id):
    try:
        invoice = get_object_or_404(Invoice, id=id)
        invoice_type = 'invoice'
        invoice_number = invoice.invoice_number
    except Http404:
        invoice = get_object_or_404(Quote, id=id)
        invoice_type = 'quotation'
        invoice_number = invoice.invoice_number
    business = get_user_business(request.user)
    share_link = request.build_absolute_uri(
        f"http://localhost:8000/lbs/billing/details/{invoice_number}/?type={invoice_type}"
    )
    discount = 0
    # calculate VAT
    if invoice.tax_calc_type == 'forward':
        net_amount = invoice.total_amount
        response = calculate_vat(net_amount=invoice.total_amount, vat_rate=invoice.tax)
    if invoice.tax_calc_type == 'reverse':
        total_amount = invoice.total_amount
        response = calculate_vat(total_price=invoice.total_amount, vat_rate=invoice.tax, mode='reverse')
    
    
    context = {
        "invoice": invoice,
        "share_link": share_link,
        "business": business,
        "invoice_type": invoice_type,
        'discount': discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
    }
    return render(request, "commanddesk/invoice_detail.html", context)

@custom_login_required
def invoice_edit(request, id):
    # Fetch the invoice and its items
    try:
        invoice = get_object_or_404(Invoice, invoice_number=id)
        content_type = ContentType.objects.get_for_model(Invoice)
    except Http404:
        invoice = get_object_or_404(Quote, invoice_number=id)
        content_type = ContentType.objects.get_for_model(Quote)
    InvoiceItemFormSet = formset_factory(InvoiceItemForm, extra=1)

    if request.method == "POST":
        # Process the main invoice form
        invoice.name = request.POST.get("name")
        invoice.due_date = request.POST.get("due_date")
        invoice.tax = request.POST.get("tax")
        invoice.tax_calc_type = request.POST.get("tax_calc_type")
        invoice.save()

        # Process the formset
        formset = InvoiceItemFormSet(request.POST, prefix='form')
        if formset.is_valid():
            # Delete existing items to avoid duplicates
            if isinstance(invoice, Invoice):
                InvoiceItem.objects.filter(invoice=invoice).delete()
            else:
                InvoiceItem.objects.filter(quote=invoice).delete()

            # Save new items
            for form in formset:
                if form.cleaned_data:
                    InvoiceItem.objects.create(
                        content_type=content_type,
                        object_id=invoice.id,
                        name=form.cleaned_data['name'],
                        description=form.cleaned_data['description'],
                        quantity=form.cleaned_data['quantity'],
                        unit_price=form.cleaned_data['unit_price'],
                    )

            messages.success(request, "Invoice updated successfully.")
            return redirect("invoice_detail", invoice.id)
        else:
            # formset errors for debugging
            messages.error(request, f"Please correct the errors below. {formset.errors}")
    else:
        # Pre-fill the form with existing invoice data
        initial_data = {
            'name': invoice.name,
            'due_date': invoice.due_date,
            'tax': invoice.tax,
            'tax_calc_type': invoice.tax_calc_type,
        }

        # Pre-fill the formset with existing items
        items = invoice.items.all()
        initial_items = [
            {
                'name': item.name,
                'description': item.description,
                'quantity': item.quantity,
                'unit_price': item.unit_price,
            }
            for item in items
        ]
        formset = InvoiceItemFormSet(initial=initial_items, prefix='form')

    return render(request, "commanddesk/invoice_edit.html", {
        'invoice': invoice,
        'formset': formset,
        'initial_data': initial_data,
        'invoice_type': request.GET.get('type', 'invoice'),
    })

@csrf_exempt
def pay_invoice(request, identifier):
    success_url = request.build_absolute_uri(reverse("lipila:success"))
    fail_url = request.build_absolute_uri(reverse("lipila:fail"))
    invoice_t = request.GET.get('type', None)
     # Check if identifier matches a UUID or short invoice number
    if len(identifier) > 12:  # UUID is longer than a typical short number
        # get parameter
        if invoice_t == 'invoice':
            invoice = get_object_or_404(Invoice, invoice_number=identifier)
        else:
            invoice = get_object_or_404(Quote, uuid=identifier)
    else:
        if invoice_t == 'invoice':
            invoice = get_object_or_404(Invoice, invoice_number=identifier)
        else:
            invoice = get_object_or_404(Quote, invoice_number=identifier)        
    
    request.session['invoice_number'] = str(invoice.uuid)
    if request.method == "POST":
        if invoice.status == Invoice.InvoiceStatus.PAID:
            messages.error(request, "This invoice has already been paid.")
            return redirect('invoice_payment', identifier=str(invoice.uuid))

        payment_amount = request.POST.get('amount')
        payment_option = request.POST.get('pay_later')
        if not payment_amount or float(payment_amount) != float(invoice.amount):
            messages.error(request, "Invalid payment amount.")
            return redirect('invoice_payment', identifier=str(invoice.uuid))
        business = get_object_or_404(Businesse, owner=invoice.created_by)
        transaction_id = generate_reference()
        if payment_option:
            # Create a transaction for the payment
            transaction = create_transaction(
            business.owner,
            business,
            payment_amount,
            request.user.kyc_data.mobile_money_number,
            transaction_id,
            description="Pay Later",
            transaction_type="payment",
            )
            transaction.save()

        # Mark invoice as paid (add payment gateway integration here)
        invoice.status = Invoice.InvoiceStatus.PAID
        invoice.save()
        
        messages.success(request, "Payment successful. Thank you!")
        return JsonResponse({
            "success": True, "message": "Payment successful.", "success_url": success_url
            })
    business = get_object_or_404(Businesse, owner=invoice.created_by)
    items = invoice.items.all()
    discount = 0
    # calculate VAT
    if invoice.tax_calc_type == 'forward':
        net_amount = invoice.total_amount
        response = calculate_vat(net_amount=invoice.total_amount, vat_rate=invoice.tax)
    if invoice.tax_calc_type == 'reverse':
        total_amount = invoice.total_amount
        response = calculate_vat(total_price=invoice.total_amount, vat_rate=invoice.tax, mode='reverse')
    context = {
        'invoice': invoice,
        'invoice_type': invoice_t,
        'items':items,
        'business':business,
        'discount': discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
        }
    return render(request, "commanddesk/invoice_payment.html", context)

def quotation_create(request):
    """
    Creates a quote for a customer listed in the system.
    """
    # Get all customers for a business
    business = get_user_business(request.user)
    customers = Customer.objects.filter(business=business)
    InvoiceItemFormSet = formset_factory(InvoiceItemForm, extra=1)
    if request.method == "POST":
        print('data submitted')
        print(request.POST)
        formset = InvoiceItemFormSet(request.POST, prefix='form')
        customer = get_object_or_404(Customer, id=request.POST.get('bill_to'))
        if formset.is_valid():
            name = request.POST.get("name")
            due_date = request.POST.get("due_date")
            quote = Quote.objects.create(
                name=name,
                created_by=request.user,
                customer=customer,
                due_date=due_date,
            )
            content_type = ContentType.objects.get_for_model(Quote)

            for form in formset:
                if form.cleaned_data:
                    InvoiceItem.objects.create(
                        content_type=content_type,
                        object_id=quote.id,
                        name=form.cleaned_data['name'],
                        description=form.cleaned_data['description'],
                        quantity=form.cleaned_data['quantity'],
                        unit_price=form.cleaned_data['unit_price'],
                    )

            messages.success(request, "Quote created successfully.")
            return redirect("invoice_detail", quote.id)
        else:
            formset = InvoiceItemFormSet(prefix='form')
            item_form = InvoiceItemForm()
            messages.error(request, f"Please correct the errors below.")
            return render(request, "commanddesk/quotation_create.html", {
                "item_form": item_form,
                'formset': formset,
                "customers": customers,
            })
    else:
        formset = InvoiceItemFormSet(prefix='form')
        item_form = InvoiceItemForm()

        return render(request, "commanddesk/quotation_create.html", {
            "item_form": item_form,
            'formset': formset,
            "customers": customers,
        })

# Hr views
def hr_employees_view(request):
    return render(request, 'hr/employees.html')

def hr_payroll_view(request):
    return render(request, 'hr/payroll.html')

def hr_leave_view(request):
    return render(request, 'hr/leave.html')

def hr_recruitment_view(request):
    return render(request, 'hr/recruitment.html')

def hr_performance_view(request):
    return render(request, 'hr/performance.html')

# costs views
def cost_estimates_view(request):
    return render(request, 'costs/estimates.html')

def platform_costs_view(request):
    return render(request, 'costs/platform.html')