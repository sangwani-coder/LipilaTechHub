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

from CommandDesk.decorators import custom_login_required, premium_account_required
from api.utils import generate_reference
from lipila.utils import get_bill_to_object, get_user_business
from .models import Bill, Document, DocumentItem, Transaction, Businesse, Customer
from .forms import BillForm, DocumentForm, CustomerForm, DocumentItemForm
from .utils import total_amount_collected_for_user, create_transaction, calculate_vat

now = timezone.localtime(timezone.now())
DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1)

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
@premium_account_required
@custom_login_required
def customer_create(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.business = Businesse.objects.get(owner=request.user)
            customer.save()
            messages.success(request, "Customer created successfully.")
            return redirect("customer_list")
    else:
        form = CustomerForm()
    return render(request, "commanddesk/customer_add.html", {"form": form})

@custom_login_required
def customer_detail(request, id):
    customer = get_object_or_404(Customer, id=id)
    return render(request, "commanddesk/customer_detail.html", {"customer": customer})  

@custom_login_required
def customer_edit(request, id):
    customer = get_object_or_404(Customer, id=id)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, "Customer updated successfully.")
            return redirect("customer_list")
        else:
            messages.error(request, 'Plese correct the errors below!')
            form = CustomerForm(instance=customer)
            return render(request, "commanddesk/customer_edit.html", {"form": form})
    else:
        form = CustomerForm(instance=customer)
    return render(request, "commanddesk/customer_edit.html", {"form": form})

@custom_login_required
def customer_list(request):
    if request.user.is_staff:
        customers = Businesse.objects.filter().order_by('-created_at')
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

@custom_login_required
def create_invoice_quote(request):
    """
    Creates an invoice or quote and redirects the user to edit the document.
    Gives option user to selecte customer to bill and type of document.
    """
    business = get_user_business(request.user)
    if request.method == "POST":
        document_type = request.POST.get("document_type")
        customer_id = request.POST.get("customer_id")
        customer = get_object_or_404(Customer, id=customer_id)

        document = Document.objects.create(
                created_by=request.user,
                customer=customer,
                document_type=document_type.upper(),
            )
        return redirect("document_edit", id=document.document_number)
    customers = Customer.objects.filter(business=business)
    context = {"customers": customers}
    return render(request, "commanddesk/create_invoice_quote.html", {"customers": customers})


# Invoice Views
@custom_login_required
def document_create(request, bill_to_id):
    """
    Creates a document (invoice, quote, or receipt) for a customer.

    Args:
        bill_to_id (int): The ID of the customer to bill.
    """
    try:
        customer = get_bill_to_object(bill_to_id)
    except Http404:
        messages.error(request, "Invalid Customer ID provided.")
        return redirect("document_list", 'documents')

    document_type = request.GET.get("type", 'INVOICE')  # Default to Invoice
    doc_types = ['INVOICE', 'QUOTE']
    DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1)

    if request.method == "POST":
        if document_type.upper() not in doc_types:
            messages.error(request, f"Invalid Document type selected")
            formset = DocumentItemFormSet(prefix='form')
            return render(request, "commanddesk/document_create.html", {
                "document_type": document_type,
                'bill_to': customer,
                'formset': formset,
            })
        formset = DocumentItemFormSet(request.POST, prefix='form')
        if formset.is_valid():
            due_date = request.POST.get("due_date")
            # transform the due date to a timezone aware datetime object
            aware_due_date = timezone.make_aware(timezone.datetime.strptime(due_date, "%Y-%m-%d"))

            document = Document.objects.create(
                created_by=request.user,
                customer=customer,
                due_date=aware_due_date,
                document_type=document_type.upper(),
            )
            content_type = ContentType.objects.get_for_model(Document)

            for form in formset:
                if form.cleaned_data:
                    DocumentItem.objects.create(
                        content_type=content_type,
                        object_id=document.id,
                        name=form.cleaned_data['name'],
                        description=form.cleaned_data['description'],
                        quantity=form.cleaned_data['quantity'],
                        unit_price=form.cleaned_data['unit_price'],
                    )

            messages.success(request, f"{document.get_document_type_display()} created successfully.")
            return redirect("document_detail", document.id)
        else:
            messages.error(request, f"Please correct the errors below. {formset.errors}")
            formset = DocumentItemFormSet(prefix='form')
            return render(request, "commanddesk/document_create.html", {
                "document_type": document_type,
                'bill_to': customer,
                'formset': formset,
            })

    else:
        formset = DocumentItemFormSet(prefix='form')

    return render(request, "commanddesk/document_create.html", {
        "document_type": document_type,
        'bill_to': customer,
        'formset': formset,
    })


@custom_login_required
def document_edit(request, id):
    """
    Edit an invoice, quote, or receipt.

    Args:
        id (int): The ID of the document to edit.
    """
    document = get_object_or_404(Document, document_number=id)  # Use the unified model
    content_type = ContentType.objects.get_for_model(Document)
    DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1)

    if request.method == "POST":
        # Process the main document form
        due_date  = request.POST.get("due_date")
        document.due_date = timezone.make_aware(timezone.datetime.strptime(due_date, "%Y-%m-%d"))
        document.tax = request.POST.get("tax")
        document.tax_calc_type = request.POST.get("tax_calc_type")
        document.save()

        # Process the formset
        formset = DocumentItemFormSet(request.POST, prefix='form')
        if formset.is_valid():
            # Delete existing items to avoid duplicates
            DocumentItem.objects.filter(document=document).delete()

            # Save new items
            for form in formset:
                if form.cleaned_data:
                    DocumentItem.objects.create(
                        content_type=content_type,
                        object_id=document.id,
                        name=form.cleaned_data['name'],
                        description=form.cleaned_data['description'],
                        quantity=form.cleaned_data['quantity'],
                        unit_price=form.cleaned_data['unit_price'],
                    )

            messages.success(request, f"{document.get_document_type_display()} updated successfully.")
            return redirect("document_detail", document.id)
        else:
            messages.error(request, f"Please correct the errors below. {formset.errors}")
    else:
        # Pre-fill the form with existing document data
        initial_data = {
            'due_date': document.due_date,
            'tax': document.tax,
            'tax_calc_type': document.tax_calc_type,
        }

        # Pre-fill the formset with existing items
        items = document.items.all()
        initial_items = [
            {
                'name': item.name,
                'description': item.description,
                'quantity': item.quantity,
                'unit_price': item.unit_price,
            }
            for item in items
        ]
        formset = DocumentItemFormSet(initial=initial_items, prefix='form')

    return render(request, "commanddesk/document_edit.html", {
        'document': document,
        'formset': formset,
        'initial_data': initial_data,
        'document_type': document.document_type,  # Pass document type to the template
    })

@custom_login_required
def document_list(request, document_type):
    """
    List all documents/quotations created by the authenticated user.

    Args:
        document_type (str): The type of invoice to list. Options ['INVOICE', 'QUOTE', 'RECEIPT'].
    """
    document_type = request.GET.get('document_type', 'invoice')  # Default to 'invoice'
    status = request.GET.get('status', '')
  
    if document_type == 'invoice':
        documents = Document.objects.filter(created_by=request.user, document_type='INVOICE').order_by('-created_at')
        if status:
            documents = documents.filter(status=status)
    elif document_type == 'quote':
        documents = Document.objects.filter(created_by=request.user, document_type='QUOTE').order_by('-created_at')
        if status:
            documents = documents.filter(status=status)
    elif document_type == 'receipt':
        documents = Document.objects.filter(created_by=request.user, document_type='RECEIPT').order_by('-created_at')
    elif document_type == 'all':
        documents = Document.objects.filter(created_by=request.user).order_by('-created_at')

    document_paginator = Paginator(documents, 10)
    page_number = request.GET.get('page')
    documents = document_paginator.get_page(page_number)
    
    context = {
        "documents": documents,
        "document_type": document_type,
    }
    return render(request, "commanddesk/document_list.html", context)
    
@custom_login_required
@csrf_exempt
def document_detail(request, id):
    """
    Display details of an invoice or quotation.
    Args:
        id (int): The ID of the invoice or quotation to display.
    """
    try:
        document = get_object_or_404(Document, id=id)
    except Http404:
        messages.error(request, "Invalid document ID provided.")
        return redirect("document_list", 'documents')

    business = get_user_business(request.user)
    share_link = request.build_absolute_uri(
        f"http://localhost:8000/lbs/billing/details/{document.document_number}/?type={document.document_type}"
    )
    discount = 0
    # calculate VAT
    if document.tax_calc_type == 'forward':
        net_amount = document.total_amount
        response = calculate_vat(net_amount=document.total_amount, vat_rate=document.tax)
    if document.tax_calc_type == 'reverse':
        total_amount = document.total_amount
        response = calculate_vat(total_price=document.total_amount, vat_rate=document.tax, mode='reverse')
    
    
    context = {
        "document": document,
        "share_link": share_link,
        "business": business,
        "document_type": document.document_type,
        'discount': discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
    }
    return render(request, "commanddesk/document_detail.html", context)


@custom_login_required
def document_delete(request, id):
    """
    Delete an invoice, quote, or receipt.

    Args:
        id (int): The ID of the document to delete.
    """
    if request.method == 'POST':
        document = get_object_or_404(Document, id=id)
        document.delete()
        messages.success(request, f"Document number {document.document_number} deleted successfully.")
        return redirect("document_list", 'documents')


@custom_login_required
def update_doc_status(request, id):
    """
    Updates the document status based on status
    Invoice is paid Quote is sent
    Args:
        id (int): The ID of the invoice to mark as paid.
    """
    if request.method == 'POST':
        document = get_object_or_404(Document, id=id)
        status = request.POST.get('status')
        print(status)
        if status == 'sent':
            document.status = Document.QuoteStatus.SENT
            messages.success(request, f"Quote {document.document_number} sent to customer.")
        elif status == 'paid':
            document.status = Document.InvoiceStatus.PAID
            messages.success(request, f"Invoice {document.document_number} marked as paid.")
        else:
            messages.info(request, "Unknown status provided.")
        document.save()
        return redirect("document_detail", document.id)

@csrf_exempt
def pay_invoice(request, identifier):
    success_url = request.build_absolute_uri(reverse("lipila:success"))
    fail_url = request.build_absolute_uri(reverse("lipila:fail"))
    document_t = request.GET.get('type', None)
     # Check if identifier matches a UUID or short invoice number
    if len(identifier) > 12:  # UUID is longer than a typical short number
        document = get_object_or_404(Document, document_number=identifier)
    else:
        document = get_object_or_404(Document, document_number=identifier)
        
    request.session['document_number'] = str(document.uuid)
    if request.method == "POST":
        if document.status == Document.InvoiceStatus.PAID:
            messages.error(request, "This invoice has already been paid.")
            return redirect('document_payment', identifier=str(document.uuid))

        payment_amount = request.POST.get('amount')
        payment_option = request.POST.get('pay_later')
        if not payment_amount or float(payment_amount) != float(document.amount):
            messages.error(request, "Invalid payment amount.")
            return redirect('invoice_payment', identifier=str(document.uuid))
        business = get_object_or_404(Businesse, owner=document.created_by)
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
        document.status = Document.InvoiceStatus.PAID
        document.save()
        
        messages.success(request, "Payment successful. Thank you!")
        return JsonResponse({
            "success": True, "message": "Payment successful.", "success_url": success_url
            })
    business = get_object_or_404(Businesse, owner=document.created_by)
    items = document.items.all()
    discount = 0
    # calculate VAT
    if document.tax_calc_type == 'forward':
        net_amount = document.total_amount
        response = calculate_vat(net_amount=document.total_amount, vat_rate=document.tax)
    if document.tax_calc_type == 'reverse':
        total_amount = document.total_amount
        response = calculate_vat(total_price=document.total_amount, vat_rate=document.tax, mode='reverse')
    context = {
        'invoice': document,
        'document_type': document_t,
        'items':items,
        'business':business,
        'discount': discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
        }
    return render(request, "commanddesk/invoice_payment.html", context)

# costs views
def cost_estimates_view(request):
    return render(request, 'costs/estimates.html')

def platform_costs_view(request):
    return render(request, 'costs/platform.html')