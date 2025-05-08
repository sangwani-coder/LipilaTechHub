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

from commanddesk.decorators import custom_login_required, premium_account_required
from api.utils import generate_reference
from lipila.utils import get_bill_to_object, get_user_business
from .models import (
    Document, DocumentItem, Transaction, Businesse, Customer,
    Testimonial)
from .forms import (
    CustomerForm, DocumentItemForm,
    TestimonialForm)
from .utils import create_transaction, calculate_vat

DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1)

@custom_login_required
def admin_dashboard_view(request):
    """
    Renders the admin dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    # Get transactions (Collections, Withdrawals)
    transactions_list = Transaction.objects.filter(owner=request.user).order_by("-created_on")
    paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)
    context = {
        "transactions": transactions,
    }
    return render(request, "commanddesk/dashboard.html", context)


def contact_us_view(request):
    """Manages the customer conatc form.
    """
    if request.method == "POST":
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        # Prepare email content
        email_subject = f"New Inquiry about {subject.capitalize()} from {email}"
        email_body = f"Email: {email}\nSubject: {subject}\n\nMessage:\n{message}"
        sender_email = settings.DEFAULT_FROM_EMAIL
        recipient_emails = [settings.ADMIN_USER_EMAIL]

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
    """Renders the index page
    """
    testimonials = Testimonial.objects.filter(is_approved=True)
    context = {
        "testimonials": testimonials,
    }
    return render(request, "index.html", context)

def about(request):
    """Renders the adbout page
    """
    return render(request, "commanddesk/about.html")


# Customer views
@premium_account_required
@custom_login_required
def customer_create(request):
    """Creates a new customer
    """
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.business = Businesse.objects.get(owner=request.user)
            customer.created_by = request.user
            customer.save()
            messages.success(request, "Customer created successfully.")
            return redirect("customer_list")
    else:
        form = CustomerForm()
    return render(request, "commanddesk/customer_add.html", {"form": form})

@custom_login_required
def customer_detail(request, id):
    """
    Renders the detailed customer info
    """
    customer = get_object_or_404(Customer, id=id)
    return render(request, "commanddesk/customer_detail.html", {"customer": customer})  

@custom_login_required
def customer_edit(request, pk):
    """ Updates a customer information.
    """
    customer = get_object_or_404(Customer, id=pk)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.updated_by = request.user
            customer.updated_on = timezone.now()
            customer.save()
            messages.success(request,
                             f"Success: {customer.first_name} {customer.last_name} Updated.")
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
    """Handles listing all customers of a business.
    """
    if request.user.is_staff:
        customers = Businesse.objects.filter().order_by('-created_on')
    else:
        business = get_object_or_404(Businesse, owner=request.user)
        customers = Customer.objects.filter(business=business).order_by('-created_on')
    context = {
        "customers": customers,
    }
    return render(request, "commanddesk/customers_list.html", context)

# Accounts views
def accounts_reports_view(request):
    return render(request, 'accounts/reports.html')

@custom_login_required
def create_sales_doc(request):
    """
    Creates a sales document to bill to selected customer.
    """
    business = get_user_business(request.user)
    if request.method == "POST":
        document_type = request.POST.get("document_type")
        customer_id = request.POST.get("customer_id")
        customer = get_object_or_404(Customer, id=customer_id)

        try:
            document = Document.objects.create(
                created_by=request.user,
                customer=customer,
                document_type=document_type.upper(),
            )
            return redirect("document_edit", id=document.document_number)
        except ValueError as e:
            if 'Unsupported Document type specified' in str(e):
                return render(request, '400.html', {
                    'error_message': str(e),
                    'error_type': 'Document Error'
                }, status=400)
        
    customers = Customer.objects.filter(business=business)
    return render(request, "commanddesk/create_sales_doc.html", {"customers": customers})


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
    document = get_object_or_404(Document, document_number=id)
    if document.status == Document.InvoiceStatus.PAID:
        messages.error(request, "This document has already been paid.")
        return redirect("document_detail", document.id)
    
    content_type = ContentType.objects.get_for_model(Document)
    DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1, can_delete=True)

    initial_data = {
        'due_date': document.due_date if document.due_date else '',
        'tax': document.tax,
        'tax_calc_type': document.tax_calc_type,
    }

    if request.method == "POST":
        try:
            # Process main document form
            due_date = request.POST.get("due_date")
            if due_date:
                document.due_date = timezone.make_aware(timezone.datetime.strptime(due_date, "%Y-%m-%d"))
            document.tax = request.POST.get("tax")
            document.tax_calc_type = request.POST.get("tax_calc_type")
            document.save()

            # Process formset
            formset = DocumentItemFormSet(request.POST, prefix='form')
            if formset.is_valid():
                # Get all existing items for this document
                existing_items = document.items.all()
                existing_ids = set(item.id for item in existing_items)
                submitted_ids = set()
                
                # Process each form in the formset
                for form in formset:
                    if form.cleaned_data:
                        item_id = form.cleaned_data.get('id')
                        
                        # If form is marked for deletion and has an ID
                        if form.cleaned_data.get('DELETE') and item_id:
                            DocumentItem.objects.filter(id=item_id).delete()
                            continue
                            
                        # If it's an existing item being updated
                        if item_id:
                            submitted_ids.add(item_id)
                            item = existing_items.get(id=item_id)
                            if item:
                                item.name = form.cleaned_data['name']
                                item.description = form.cleaned_data['description']
                                item.quantity = form.cleaned_data['quantity']
                                item.unit_price = form.cleaned_data['unit_price']
                                item.save()
                        # If it's a new item
                        else:
                            DocumentItem.objects.create(
                                content_type=content_type,
                                object_id=document.id,
                                name=form.cleaned_data['name'],
                                description=form.cleaned_data['description'],
                                quantity=form.cleaned_data['quantity'],
                                unit_price=form.cleaned_data['unit_price'],
                            )
                
                # Delete items that weren't in the submitted formset
                items_to_delete = existing_ids - submitted_ids
                if items_to_delete:
                    DocumentItem.objects.filter(id__in=items_to_delete).delete()

                messages.success(request, f"{document.get_document_type_display()} updated successfully.")
                return redirect("document_detail", document.id)
            else:
                messages.error(request, "Please correct the errors below.")
                
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
    else:
        # Pre-fill formset with existing items for GET request
        items = document.items.all()
        initial_items = [
            {
                'id': item.id,
                'name': item.name,
                'description': item.description,
                'quantity': item.quantity,
                'unit_price': item.unit_price,
                'DELETE': False,
            }
            for item in items
        ]
        formset = DocumentItemFormSet(initial=initial_items, prefix='form')

    return render(request, "commanddesk/document_edit.html", {
        'document': document,
        'formset': formset,
        'initial_data': initial_data,
        'document_type': document.document_type,
    })

@custom_login_required
def document_list(request, document_type):
    """
    List all documents/quotations created by the authenticated user.

    Args:
        document_type (str): The type of invoice to list.
        Options ['INVOICE', 'QUOTE', 'RECEIPT', 'PURCHASE_ORDER', 'SALES_ORDER'].
    """
    document_type = request.GET.get('document_type', 'all')  # Default to 'invoice'
    status = request.GET.get('status', '')

    try:
        if document_type == 'invoice':
            documents = Document.objects.filter(created_by=request.user, document_type='INVOICE').order_by('-created_on')
            if status:
                documents = documents.filter(status=status)
        elif document_type == 'quote':
            documents = Document.objects.filter(created_by=request.user, document_type='QUOTE').order_by('-created_on')
            if status:
                documents = documents.filter(status=status)
        # elif document_type == 'purchase_order':
        #     documents = Document.objects.filter(created_by=request.user, document_type='PURCHASE_ORDER').order_by('-created_on')
        elif document_type == 'sales_order':
            documents = Document.objects.filter(created_by=request.user, document_type='SALES_ORDER').order_by('-created_on')
        elif document_type == 'receipt':
            documents = Document.objects.filter(created_by=request.user, document_type='RECEIPT').order_by('-created_on')
        elif document_type == 'all':
            documents = Document.objects.filter(created_by=request.user).order_by('-created_on')
    except ValueError as e:
        if 'Invalid Document type' in str(e):
            return render(request, '400.html', {
                'error_message': str(e),
                'error_type': 'Document Error'
            }, status=400)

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
    base_url = settings.BASE_URL
    share_link = request.build_absolute_uri(
        f"{base_url}/lbs/billing/details/{document.document_number}/?type={document.document_type}"
    )
    discount = 0
    # calculate VAT
    if document.tax_calc_type == 'forward':
        response = calculate_vat(net_amount=document.total_amount, vat_rate=document.tax)
    if document.tax_calc_type == 'reverse':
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
        if status == 'sent':
            document.status = Document.QuoteStatus.SENT
            messages.success(request, f"{document.document_number} Marked as sent.")
        elif status == 'ready':
            if document.document_type == 'QUOTE':
                document.status = Document.QuoteStatus.READY
            elif document.document_type == 'INVOICE':
                document.status = Document.InvoiceStatus.READY
            messages.success(request, f"{document.document_number} marked as ready to share.")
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
            'mtn',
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
        response = calculate_vat(net_amount=document.total_amount, vat_rate=document.tax)
    if document.tax_calc_type == 'reverse':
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


def submit_testimonial(request):
    """Handles the submission of customer testimonials."""
    if request.method == 'POST':
        form = TestimonialForm(request.POST)
        if form.is_valid():
            testimonial = form.save(commit=False)
            # Link the testimonial to the authenticated user (if available)
            if request.user.is_authenticated:
                testimonial.user = request.user
            # Auto Approve the testimonial if rating is above 3
            if testimonial.rating > 3:
                testimonial.is_approved = True
            testimonial.save()
            messages.success(request, 'Thank you for your testimonial!')
            return redirect('view_testimonials')
    else:
        form = TestimonialForm()

    return render(request, 'submit_testimonial.html', {'form': form})

def view_testimonials(request):
    """Renders customer testimonials page
    """
    testimonials = Testimonial.objects.filter(is_approved=True)
    return render(request, 'view_testimonials.html', {'testimonials': testimonials})


def lipila_promos(request):
    """Manages promotions run by lbs
    """
    promos = None
    return render(request, 'promos.html', {'promos': promos})