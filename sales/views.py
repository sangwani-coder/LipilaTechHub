from decimal import Decimal
import requests
from django.http import JsonResponse, HttpResponse, Http404, FileResponse
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from django.http import JsonResponse, Http404
from django.forms import formset_factory
from django.views.decorators.csrf import csrf_exempt
from django.contrib.contenttypes.models import ContentType
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import qrcode
import io
from api.utils import generate_reference
from commanddesk.models import (
    Document, Businesse, Transaction,
    Customer, InvoicePayment, DocumentDownload,
    DocumentItem, Transaction, Document, DocumentItem, Bill)
from commanddesk.decorators import custom_login_required, premium_account_required, business_account_required
from commanddesk.utils import (
    create_transaction,
    update_transaction_status,
    request_withdrawal,
    process_withdrawal, total_costs_for_business,
    recent_activities, calculate_vat, create_transaction,
)
from commanddesk.forms import DocumentItemForm, CustomerForm
from lipila.utils import get_business_profile, get_bill_to_object
                            
from sales.utils import (generate_pdf_receipt, generate_pdf_document, get_business_new_customers,
                          generate_transactions_statement_pdf)
from lipila.utils import apply_discount, update_discount_usage_count
from lipila.models import (
    PayLaterFee, PayLaterTransaction, Product, PosTransaction, Discount,
    LipilaPromotionDiscount)

DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1)

# Global variables
NOW = timezone.localtime(timezone.now())
LIPILA_MTN_ENDPOINT = settings.LIPILA_MTN_ENDPOINT
LIPILA_AIRTEL_ENDPOINT = settings.LIPILA_AIRTEL_ENDPOINT
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


def index(request):
    context = {
        "show_feature":True,"year":2025
    }
    return render(request, 'sales/index.html', context)

# Customer views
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
            return redirect("quickquote:customer_list")
    else:
        form = CustomerForm()
    return render(request, "sales/customer/customer_add.html", {"form": form})

@custom_login_required
def customer_detail(request, id):
    """
    Renders the detailed customer info
    """
    customer = get_object_or_404(Customer, id=id)
    return render(request, "sales/customer/customer_detail.html", {"customer": customer})  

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
            customer.updated_on = NOW
            customer.save()
            messages.success(request,
                             f"Success: {customer.first_name} {customer.last_name} Updated.")
            return redirect("quickquote:customer_list")
        else:
            messages.error(request, 'Plese correct the errors below!')
            form = CustomerForm(instance=customer)
            return render(request, "sales/customer/customer_edit.html", {"form": form})
    else:
        form = CustomerForm(instance=customer)
    return render(request, "sales/customer/customer_edit.html", {"form": form})

@custom_login_required
def customer_list(request):
    """Handles listing all customers of a business.
    """
    business = get_object_or_404(Businesse, owner=request.user)
    customers = Customer.objects.filter(business=business).order_by('-created_on')
    context = {
        "customers": customers,
    }
    return render(request, "sales/customer/customers_list.html", context)

@custom_login_required
def create_sales_doc(request):
    """
    Creates a sales document to bill to selected customer.
    """
    business = get_business_profile(request.user)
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
            return redirect("quickquote:document_edit", id=document.document_number)
        except ValueError as e:
            if 'Unsupported Document type specified' in str(e):
                return render(request, '400.html', {
                    'error_message': str(e),
                    'error_type': 'Document Error'
                }, status=400)
        
    customers = Customer.objects.filter(business=business)
    return render(request, "sales/document/create_sales_doc.html", {"customers": customers})


# Invoice Views
@custom_login_required
def convert_quote_to_invoice(request, id):
    """ Converts a quote to an invoice.
    Args:
        id (int): The ID of the quote to convert.
    """
    if request.method == 'POST':
        quote = get_object_or_404(Document, id=id, document_type='QUOTE')
        if quote.status != Document.QuoteStatus.CONVERTED:
            # Create a new invoice from the quote
            invoice = Document.objects.create(
                created_by=request.user,
                customer=quote.customer,
                document_type='INVOICE',
                due_date=quote.due_date,
                tax=quote.tax,
                tax_calc_type=quote.tax_calc_type,
                terms=quote.terms,
                notes=quote.notes,
                description=quote.description,
                prepared_by=quote.prepared_by,
            )
            # Copy items from quote to invoice
            for item in quote.items.all():
                DocumentItem.objects.create(
                    content_type=ContentType.objects.get_for_model(Document),
                    object_id=invoice.id,
                    name=item.name,
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                )
            # Mark the quote as converted
            quote.status = Document.QuoteStatus.CONVERTED
            quote.save()
            messages.success(request, f"Quote {quote.document_number} converted to Invoice {invoice.document_number}.")
            return redirect("quickquote:document_detail", invoice.id)
        else:
            messages.error(request, "This quote has already been converted to an invoice.")
    return redirect("quickquote:document_detail", id)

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
        return redirect("quickquote:document_list", 'documents')

    document_type = request.GET.get("type", 'INVOICE')  # Default to Invoice
    doc_types = ['INVOICE', 'QUOTE']
    DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1)

    if request.method == "POST":
        if document_type.upper() not in doc_types:
            messages.error(request, f"Invalid Document type selected")
            formset = DocumentItemFormSet(prefix='form')
            return render(request, "sales/document/document_create.html", {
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
            return redirect("quickquote:document_detail", document.id)
        else:
            messages.error(request, f"Please correct the errors below. {formset.errors}")
            formset = DocumentItemFormSet(prefix='form')
            return render(request, "sales/document/document_create.html", {
                "document_type": document_type,
                'bill_to': customer,
                'formset': formset,
            })

    else:
        formset = DocumentItemFormSet(prefix='form')

    return render(request, "sales/document/document_create.html", {
        "document_type": document_type,
        'bill_to': customer,
        'formset': formset,
    })


@custom_login_required
def document_edit(request, id):
    document = get_object_or_404(Document, document_number=id)
    if document.status == Document.InvoiceStatus.PAID:
        messages.error(request, "This document has already been paid.")
        return redirect("quickquote:document_detail", document.id)
    
    content_type = ContentType.objects.get_for_model(Document)
    DocumentItemFormSet = formset_factory(DocumentItemForm, extra=1, can_delete=True)

    initial_data = {
        'due_date': document.due_date if document.due_date else '',
        'tax': document.tax,
        'tax_calc_type': document.tax_calc_type,
        'terms': document.terms,
        'notes': document.notes,
        'description': document.description,
        'prepared_by': document.prepared_by,
    }

    if request.method == "POST":
        try:
            # Process main document form
            due_date = request.POST.get("due_date")
            if due_date:
                document.due_date = timezone.make_aware(timezone.datetime.strptime(due_date, "%Y-%m-%d"))
            document.tax = request.POST.get("tax")
            document.tax_calc_type = request.POST.get("tax_calc_type")
            document.terms = request.POST.get("terms")
            document.notes = request.POST.get("notes")
            document.description = request.POST.get("description")
            document.prepared_by = request.POST.get("prepared_by")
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
                return redirect("quickquote:document_detail", document.id)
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

    return render(request, "sales/document/document_edit.html", {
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
    return render(request, "sales/document/document_list.html", context)
    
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
        return redirect("quickquote:document_list", 'documents')

    business = get_business_profile(request.user)
    base_url = settings.BASE_URL
    share_link = request.build_absolute_uri(
        f"{base_url}:8000/sales/billing/details/{document.document_number}/?type={document.document_type}"
    )
    discount = 0
    # calculate VAT
    if document.tax_calc_type == 'forward':
        response = calculate_vat(net_amount=document.total_amount, vat_rate=document.tax)
    if document.tax_calc_type == 'reverse':
        response = calculate_vat(total_price=document.total_amount, vat_rate=document.tax, mode='reverse')
    
    payment_methods = ['airtel', 'mtn', 'cash', 'bank_transfer']
    # get payments if exists
    if document.document_type == 'INVOICE':
        try:
            payments = InvoicePayment.objects.filter(invoice=document)
            invoice_balance = sum(p.remaining_balance for p in payments)
        except InvoicePayment.DoesNotExist:
            payments = None
    # Get download count   
    content_type = ContentType.objects.get_for_model(document)
    invoice_download_count = DocumentDownload.objects.filter(
        content_type=content_type,
        object_id=document.id
    ).count()

    context = {
        "document": document,
        "share_link": share_link,
        "business": business,
        "document_type": document.document_type,
        'discount': discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
        'payment_methods': payment_methods,
        'invoice_payments': payments if document.document_type == 'INVOICE' else None,
        'invoice_balance': invoice_balance if document.document_type == 'INVOICE' else None,
        'download_count': invoice_download_count,
    }
    return render(request, "sales/document/document_detail.html", context)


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
        return redirect("quickquote:document_list", 'documents')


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
        if document.document_type == 'INVOICE':
            if status == 'DRAFT':
                document.status = Document.InvoiceStatus.DRAFT
                document.save()
                messages.success(request, f"Invoice {document.document_number} marked as Draft.")
            elif status == 'READY':
                document.status =Document.InvoiceStatus.READY
                document.save()
                messages.success(request, f"Invoice {document.document_number} marked as Ready.")
            elif status == 'PAID':
                document.status = Document.InvoiceStatus.PAID
                document.save()
                messages.success(request, f"Invoice {document.document_number} marked as paid.")
            elif status == 'PARTIALLY_PAID':
                document.status = Document.InvoiceStatus.PARTIALLY_PAID
                document.save()
                messages.success(request, f"Invoice {document.document_number} marked as partially paid.")
            else:
                messages.error(request, "Invalid status for invoice.")
        elif document.document_type == 'QUOTE':
            if status == 'SENT':
                document.status = Document.QuoteStatus.SENT
                document.save()
                messages.success(request, f"Quote {document.document_number} sent successfully.")
            elif status == 'READY':
                document.satus = Document.QuoteStatus.READY
                document.save()
                messages.success(request, f"Quote {document.document_number} marked as Ready.")
            # accepted
            elif status == 'ACCEPTED':
                document.status = Document.QuoteStatus.ACCEPTED
                document.save()
                messages.success(request, f"Quote {document.document_number} accepted successfully.")
            elif status == 'REJECTED':
                document.status = Document.QuoteStatus.REJECTED
                document.save()
                messages.success(request, f"Quote {document.document_number} rejected successfully.")
            else:
                messages.error(request, "Invalid status for quote.")
        else:
            messages.error(request, "Unsupported document type for status update.")
        return redirect("quickquote:document_detail", document.id)

    messages.error(request, "Invalid request method. Use POST to update document status.")
    return redirect("quickquote:document_detail", id)

@custom_login_required
def invoice_payment(request, identifier):
    """Handles the payment of an invoice."""
    if request.method == "POST":
        try:
            invoice = get_object_or_404(Document, id=identifier)
        except Http404:
            messages.error(request, "Invalid invoice ID provided.")
        if invoice.status == Document.InvoiceStatus.PAID:
            messages.error(request, "This invoice has already been paid.")
            return redirect("quickquote:document_detail", invoice.id)
        payment_method = request.POST.get('payment_method', 'cash')
        if payment_method not in ['cash', 'mtn', 'airtel', 'bank_transfer']:
            messages.error(request, "Invalid payment method selected.")
            return redirect("quickquote:document_detail", invoice.id)
        amount_paid = request.POST.get('paid_amount', 0)
        payment_date = request.POST.get('paid_date', NOW)
        # convert date string to timezone aware datetime object
        if isinstance(payment_date, str):
            try:
                tz_payment_date = timezone.make_aware(timezone.datetime.strptime(payment_date, "%Y-%m-%d"))
            except ValueError:
                messages.error(request, "Invalid payment date format. Use YYYY-MM-DD")
        try:
            invoice_payment = InvoicePayment.objects.create(
                invoice=invoice,
                payment_method=payment_method,
                subtotal=amount_paid,
                payment_date=tz_payment_date,
            )
        except Exception as e:
            messages.error(request, f"Error processing payment: {str(e)}")
            return redirect("quickquote:document_detail", invoice.id)
        # Chectk if the invoice is fully paid
        if invoice_payment.remaining_balance <= 0:
            invoice.status = Document.InvoiceStatus.PAID
        else:
            invoice.status = Document.InvoiceStatus.PARTIALLY_PAID
        invoice.save()
        messages.success(request, "Invoice payment successful.")
        return redirect("quickquote:document_detail", invoice.id)


@csrf_exempt
def share_document(request, identifier):
    success_url = request.build_absolute_uri(reverse("zpay:success"))
    fail_url = request.build_absolute_uri(reverse("zpay:fail"))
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
    if document.document_type == 'INVOICE':
        try:
            payments = InvoicePayment.objects.filter(invoice=document)
            invoice_balance = sum(p.remaining_balance for p in payments)
        except InvoicePayment.DoesNotExist:
            payments = None
    context = {
        'invoice': document,
        'document_type': document_t,
        'items':items,
        'business':business,
        'discount': discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
        'invoice_payments': payments if document.document_type == 'INVOICE' else None,
        'invoice_balance': invoice_balance if document.document_type == 'INVOICE' else None,
        'report_generated_time': NOW,
        }
    return render(request, "sales/document/shared_invoice.html", context)

@custom_login_required
def product_add(request):
    """
    Adds a product to the database.
    """
    if request.method == "POST":
        business = Businesse.objects.get(owner=request.user)
        name = request.POST.get("product_name")
        price = request.POST.get("price")
        description = request.POST.get("description")
        currency = request.POST.get("currency")

        product = Product.objects.create(
            business=business,
            name=name,
            price=price,
            currency=currency,
            description=description,
            created_by=request.user,
        )
        product.save()
        messages.success(request, f"Product {name} added successfully")
        # rerender the product_add view is save_and_another is clicked
        if request.POST.get("save_and_another"):
            return render(request, "sales/product/product_add")
        # redirect to products_list view if save is clicked
        return redirect("quickquote:products_list")
    return render(request, "sales/product/product_add.html")

@custom_login_required
def product_detail(request, pk):
    """
    Displays the details of a product.
    """
    product = get_object_or_404(Product, pk=pk)

    return render(request, "sales/product/product_detail.html", {'product': product})

@custom_login_required
def products_list(request):
    """
    Displays all products in the database.
    """
    business = Businesse.objects.get(owner=request.user)
    products = Product.objects.filter(business=business).prefetch_related("discounts")
    context = {
        "products": products,
    }
    return render(request, "sales/product/products_list.html", context)


@custom_login_required
def product_edit(request, pk):
    """
    Edit the details of a product.
    """
    product = get_object_or_404(Product, pk=pk)
    start_time = NOW
    discount, created = Discount.objects.get_or_create(
        product=product,
        defaults={"value": 0, "discount_type": "percentage", "start_time": start_time},
    )

    if request.method == "POST":
        product.name = request.POST.get("product_name")
        product.price = request.POST.get("price")
        product.description = request.POST.get("description")
        product.currency = request.POST.get("currency")
        discount.value = request.POST.get("discount")
        discount.discount_type = request.POST.get("discount-type")
        discount.start_date = request.POST.get("start_date")
        product.updated_by = request.user
        product.updated_on = NOW
        product.save()
        discount.save()
        messages.success(request, f"Product {product.name} updated successfully")
        return redirect("quickquote:products_list")
    context = {
        "product": product,
        "discount": discount if discount else created,
    }
    return render(request, "sales/product/product_edit.html", context)


@custom_login_required
def product_delete(request, pk):
    """Removes a product from database"""
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted successfully")
    return redirect("quickquote:products_list")


def add_discount(request, pk):
    """
    Adds discount to product.
    """
    product = get_object_or_404(Product, id=pk)
    discounts = product.discounts.filter(start_time__lte=NOW)
    applicable_discounts = [d for d in discounts if d.is_active()]
    discounted_price = product.price

    if applicable_discounts:
        discount = applicable_discounts[0]  # Choose the first active discount
        if discount.discount_type == "percentage":
            discounted_price = product.price * (1 - discount.value / 100)
        elif discount.discount_type == "fixed":
            discounted_price = max(product.price - discount.value, 0)
        discount.usage_count += 1
        discount.save()

    return render(
        request,
        "sales/product/product_detail.html",
        {
            "product": product,
            "discounted_price": discounted_price,
            "discount": discount if applicable_discounts else None,
        },
    )
  
# Collection Views
def initiate_payment_view(request):
    """
    Get the payment code from the user and return the success and fail urls
    """
    if request.method == "POST":
        payment_code = request.POST.get("payment_code")
        success_url = request.build_absolute_uri(
            reverse("quickquote:process_payment", kwargs={"unique_id": payment_code})
        )
        fail_url = request.build_absolute_uri(reverse("quickquote:start_payment"))
        data = {
            "success": True,
            "success_url": success_url,
            "fail_url": fail_url,
        }
        return JsonResponse(data)

    if request.method == "GET":
        return render(request, "sales/payment/payment_start.html")


def process_payment_view(request, unique_id):
    """
    Find the business with the unique_id and return the payment page
    and the discount if available

    args: unique_id: str
    """
    if request.method == "GET":
        try:
            business = Businesse.objects.get(unique_id=unique_id)
            if business.discounts.is_active:
                if business.discounts.discount_type == "percentage":
                    customer_discount = business.discounts.value / 100
                else:
                    customer_discount = business.discounts.value / business.discounts.max_purchases
            else:
                customer_discount = 0
            min_purchase_amount = business.discounts.min_purchase_amount
            max_purchase_amount = business.discounts.max_purchase_amount
            discount_type = business.discounts.discount_type
        except Businesse.DoesNotExist:
            messages.error(
                request, "Invalid Pay Code!. Please check the code and try again."
            )
            return redirect(reverse('quickquote:start_payment'))
        context = {
            "customer_discount": customer_discount,
            "min_purchase_amount": min_purchase_amount,
            "max_purchase_amount": max_purchase_amount,
            "discount_type": discount_type,
            "business_name": business.name,
            "unique_id": unique_id,
        }
        return render(request, "sales/payment/payment_complete.html", context)
    return redirect(reverse('quickquote:start_payment'))


def complete_payment_view(request):
    """
    Process the payment and return the status of the payment
    """
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        unique_id = request.POST.get("unique_id")
        description = request.POST.get("description")
        user_reference_id = generate_reference()

        # Get the owner of the store

        success_url = request.build_absolute_uri(reverse("zpay:success"))
        failure_url = request.build_absolute_uri(reverse("zpay:fail"))
        try:
            related_entity = Businesse.objects.get(unique_id=unique_id)
        except Businesse.DoesNotExist:
            messages.error(request, "Payee Not found!")
            data = {
                "message": "Payee Not found!",
                "success": False,
                "fail_url": failure_url,
            }
            return JsonResponse(data, status=404)

        owner = related_entity.owner
        # Determine the endpoint to call
        if provider == 'airtel_ussd':
            transaction = create_transaction(
            owner, related_entity, amount, mobile_number, user_reference_id, provider, description=description
            )
            return render(request, "sales/airtel_ussd.html", {"transaction": transaction})

        api_url = LIPILA_MTN_ENDPOINT if provider == "mtn" else LIPILA_AIRTEL_ENDPOINT

        # Save the transaction in the business' Collections before applying lipila promo discount
        transaction = create_transaction(
            owner, related_entity, amount, mobile_number, user_reference_id, provider, description=description
        )
        # Apply discount
        updated_total, discount, applied = apply_discount(
            related_entity, Decimal(amount)
        )
        # Make the POST request to the API endpoint
        response = requests.post(
            api_url + "?transaction=payment",
            json={
                "payer": mobile_number,
                "amount": str(int(updated_total)),
                "reference": description,
                "wallet_type": provider,
                "user_reference_id": user_reference_id,
                "api_user": owner.pk,
            },
            timeout=10,
        )
        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "pending"
            transaction.save()
            messages.success(request, "Payment Received Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/payment/",
                timeout=10
            )
            if payment_status_response.status_code == 200:
                status_update = payment_status_response.json().get("message")
                update_transaction_status(transaction.reference, status_update)
                if applied:
                    update_discount_usage_count(discount)
                data = {
                    "message": "Payment received successfully.",
                    "success": True,
                    "success_url": success_url,
                }
            return JsonResponse(data, status=200)
        transaction.status = "failed"
        transaction.save()
        messages.error(request, "Payment failed! Try again later.")
        data = {
            "message": "Payment failed! Try again later.",
            "success": False,
            "fail_url": failure_url,
        }
        return JsonResponse(data, status=200)
    messages.error(request, "Method not allowed")
    return render(request, "failed.html")


@custom_login_required
def confirm_ussd_payment(request, pk):
    """
    Confirms USSD code payment
    """
    if request.method == "POST":
        transaction = Transaction.objects.get(pk=pk)
        transaction.status = "success"
        transaction.save()
        messages.success(request, "Payment Received Successfully.")
        return redirect("zpay:success")
    messages.error(request, "Method not allowed")
    return render(request, "failed.html")

@custom_login_required
def pay_later_view(request, unique_id):
    """
    Process the payment and return the status of the payment
    """
    success_url = request.build_absolute_uri(reverse("zpay:success"))
    fail_url = request.build_absolute_uri(reverse("zpay:fail"))

    # Fetch business and user credit details
    try:
        business = get_object_or_404(Businesse, unique_id=unique_id)
    except Businesse.DoesNotExist:
        messages.error(request, "Invalid Code!. Please check the code and try again.")
        return redirect(reverse('quickquote:start_payment'))
    user_account = request.user.pay_later_account
    user_balance = user_account.available_credit
    business_available_credit = business.pay_later_settings.available_credit

    # set pending fee
    fee = PayLaterFee.objects.first().fixed_amount

    if request.method == "POST":
        try:
            # Get and validate the payment amount
            amount = Decimal(request.POST.get("amount", "0"))
            if amount <= 0:
                raise ValueError("Invalid payment amount.")
        except (ValueError, TypeError):
            messages.error(request, "Invalid amount provided.")
            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid amount provided.",
                    "fail_url": fail_url,
                }
            )

        # Ensure both user and business have sufficient credit
        if amount > user_balance:
            messages.error(request, "Insufficient credit available for your account.")
            return JsonResponse(
                {
                    "success": False,
                    "message": "Insufficient user credit.",
                    "fail_url": fail_url,
                }
            )

        if amount > business_available_credit:
            messages.error(request, "The store has insufficient credit available.")
            return JsonResponse(
                {
                    "success": False,
                    "message": "Insufficient business credit.",
                    "fail_url": fail_url,
                }
            )

        # Process payment and save transaction
        if user_account.available_credit >= amount:
            user_account.available_credit -= amount
            user_account.outstanding_balance += amount + fee
            user_account.save()

        business.pay_later_settings.used_credit += amount
        business.pay_later_settings.save()

        # Record the transaction
        transaction_id = generate_reference()
        payment = PayLaterTransaction.objects.create(
            user=request.user,
            business=business,
            amount=amount,
            status="PAID",
            reference=transaction_id,
            processing_fee=fee,
        )
        payment.save()
        transaction = create_transaction(
            business.owner,
            business,
            amount,
            'mtn',
            request.user.kyc_data.mobile_money_number,
            transaction_id,
            description="Pay Later",
            transaction_type="payment",
        )
        transaction.save()

        messages.success(request, "Payment received successfully.")
        return JsonResponse(
            {
                "success": True,
                "message": "Payment received successfully.",
                "success_url": success_url,
            }
        )

    # For GET request, render payment page
    request.session["unique_id"] = unique_id
    context = {
        "pay_later_limit": user_account.credit_limit,
        "business_name": business.name,
        "available_credit": user_account.available_credit,
        "unique_id": business.unique_id,
        "business_available_credit": business_available_credit,
        "fee": fee,
    }
    return render(request, "sales/payment/payment_paylater.html", context)


def start_invoice_payment(request):
    """
    Inititates the payment of an invoice
    """
    success_url = request.build_absolute_uri(reverse("zpay:success"))
    fail_url = request.build_absolute_uri(reverse("zpay:fail"))

    if request.method == "POST":
        invoice_number = request.POST.get("invoice_number")
        try:
            invoice_uuid = Document.objects.get(invoice_number=invoice_number).uuid
            success_url = request.build_absolute_uri(
                reverse("invoice_payment", kwargs={"identifier": invoice_uuid})
            )
            return JsonResponse({"success": True, "success_url": success_url})
        except Document.DoesNotExist:
            messages.error(request, "Invoice not found.")
            return JsonResponse(
                {
                    "success": False,
                    "fail_url": fail_url,
                    "message": "Invoice not found.",
                }
            )

    return render(request, "sales/invoice_search.html")

@custom_login_required
def request_withdraw_view(request):
    """
    Handles a users request to withdraw funds.
    """
    if request.method == "POST":
        user = request.user
        amount = request.POST.get("amount")
        account = request.POST.get("account")
        wallet_type = "mtn"

        withdrawal = request_withdrawal(user, amount, account, wallet_type)
        if withdrawal:
            messages.success(request, "Withdrawal initiated successfully.")
            return render(request, "success.html")
        messages.error(request, "Transaction failed")
        return render(request, "failed.html")


@custom_login_required
def disbursement_transactions(request):
    """
    Handles fund transfer functionality.
    """
    pending_transactions_list = Transaction.objects.filter(
        Q(transaction_type="disbursement", status="pending") | 
        Q(transaction_type="disbursement", status="failed")
    ).order_by("-created_on")
    # Check and update the status of each transaction
    for transaction in pending_transactions_list:
        update_transaction_status(transaction.reference, "disbursement")

    transactions = Transaction.objects.filter(
        transaction_type="disbursement"
    ).order_by("-created_on")
    paginator = Paginator(transactions, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    return render(
        request,
        "sales/payment/disbursement_transactions.html",
        {"transactions": transactions},
    )


@custom_login_required
def list_pending_withdrawals(request):
    """
    This view lists all pending withdrawals for the business.
    """
    withdrawals = Transaction.objects.filter(
        transaction_type="withdrawal", status="pending"
    )
    return render(
        request, "sales/payment/pending_withdrawals.html", {"withdrawals": withdrawals}
    )


@custom_login_required
def approve_withdrawal(request, pk):
    """
    Handles the logic to withdraw and send funds to users.
    """
    if request.method == "POST":
        withdraw = Transaction.objects.get(pk=pk)
        amount = withdraw.amount
        payer_msisdn = "merchant"
        payee_msisdn = withdraw.payee_msisdn
        reference = generate_reference()
        wallet_type = withdraw.wallet_type.lower()
        description = f"Payment to {payee_msisdn}"

        is_valid, message = process_withdrawal(withdraw)
        if not is_valid:
            messages.info(request, message)
            return redirect("quickquote:pending_withdrawals")

        transaction = create_transaction(
            withdraw.owner,
            request.user,
            amount,
            payer_msisdn,
            reference,
            wallet_type,
            payer=request.user,
            payee_msisdn=payee_msisdn,
            description="Pay out",
            transaction_type="disbursement",
        )

        api_url = LIPILA_MTN_ENDPOINT if wallet_type == "mtn" \
            else LIPILA_AIRTEL_ENDPOINT

        # Make the POST request to the API endpoint
        response = requests.post(
            api_url + "?transaction=disbursement",
            json={
                "payee": payee_msisdn,
                "amount": str(amount),
                "reference": description,
                "wallet_type": wallet_type,
                "user_reference_id": reference,
                "api_user": request.user.id,
            }, timeout=30
        )

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "pending"
            withdraw.status = "pending"
            withdraw.save()
            transaction.save()
            messages.success(request, f"Payment to  {payee_msisdn} Sent Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/", timeout=10
            )

            status_update = payment_status_response.json().get("message")
            # update the disbursement transaction status
            update_transaction_status(transaction.reference, status_update)
            # update the withdraw transaction status
            update_transaction_status(withdraw.reference, status_update)
            return redirect("quickquote:pending_withdrawals")
        else:
            messages.error(request, "Payment failed! Try again later.")
            transaction.status = "failed"
            transaction.save()
            return redirect("quickquote:pending_withdrawals")
    messages.error(request, "Method not allowed")
    return render(request, "failed.html")


@custom_login_required
def reject_withdrawal(request, pk):
    """
    Handles rejection of a withdraw request.
    Args:
        pk(int): The id of the transaction.
    """
    if request.method == "POST":
        withdraw = Transaction.objects.get(pk=pk)
        withdraw.status = "failed"
        reason = request.POST.get("reason")
        messages.success(request, f"Success: {reason}")
        return render(request, "success.html")


@custom_login_required
def mtn_disbursement_view(request):
    """
    This view handles the disbursement of funds to MTN mobile money wallets.
    """
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("payee")
        provider = "mtn"
        amount = request.POST.get("amount")
        description = request.POST.get("description")
        user_reference_id = generate_reference()

        # Get the payee of the store
        try:
            # get payee User instance
            business = Businesse.objects.get(phone=mobile_number).owner
        except Businesse.DoesNotExist:
            messages.error(request, "Payee not found.")
            return render(request, "failed.html")

        # Determine the endpoint to call
        api_url = LIPILA_MTN_ENDPOINT if provider == "mtn" \
            else LIPILA_AIRTEL_ENDPOINT

        transaction_id = generate_reference()
        transaction = create_transaction(
            business.owner,
            business,
            amount,
            mobile_number,
            provider,
            transaction_id,
            payer=request.user,
            description="Pay out",
            transaction_type="disbursement",
        )

        # Make the POST request to the API endpoint
        response = requests.post(
            api_url + "?transaction=disbursement",
            json={
                "payer": mobile_number,
                "amount": str(amount),
                "reference": description,
                "wallet_type": provider,
                "user_reference_id": user_reference_id,
                "api_user": request.user.id,
            }, timeout=20
        )

        success_url = reverse("zpay:success")
        fail_url = reverse("zpay:fail")

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "pending"
            transaction.save()
            messages.success(request,
                             f"Payment to  {business} Sent Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/", timeout=10
            )

            status_update = payment_status_response.json().get("message")
            update_transaction_status(transaction.reference, status_update)
            return JsonResponse(
                {"success": True, "success_url": success_url}, status=200
            )
        else:
            messages.error(request, "Payment failed! Try again later.")
            transaction.status = "failed"
            transaction.save()
            return JsonResponse({"success": False, "fail_url": fail_url}, status=200)


class AirtelDisbursementView(APIView):
    """
    Handles Airtel money payments.
    """
    def get(self, _request):
        """
        Handle get reqeust to the view.
        """
        return Response(
            {"message": "Airtel disbursement view Coming Soon"},
            status=status.HTTP_200_OK,
        )

    # not implemented yet
    def post(self, _request):
        """
        Hnadle the post request to the view.
        """
        return Response(
            {"message": "Airtel disbursement view Post- Coming Soon"},
            status=status.HTTP_200_OK,
        )

@custom_login_required
@business_account_required
def sales_dashboard_view(request):
    request.session["last_login"] = NOW.strftime("%Y-%m-%d %H:%M:%S")
    # if request.user.is_staff:
    #     return redirect(reverse("admin_dashboard"))

    business = get_business_profile(request.user)
    if business:
        if not business.is_active:
            messages.warning(request, 
                f"Your business account {business.name} is \
                currently unverified. Please check your Email or Contact us to verify.")
        request.session["business_name"] = business.name
        request.session["unique_id"] = business.unique_id
        request.session["business_category"] = business.category
        request.session['is_active'] = business.is_active
        request.session['is_verified'] = business.is_verified
        request.session['is_premium'] = business.is_premium
    else:
        return redirect(
            reverse("patron:dashboard", kwargs={"user": request.user})
        )
    
    # Calculate balance dynamically
    available_balance = Transaction.get_available_balance(request.user)
    # Sum all invoice pending amounts total with status READY or PARTIALLY_PAID
    active_invoices = Document.objects.filter(
        Q(status="READY") | Q(status="PARTIALLY_PAID"),
        created_by=request.user,
        document_type="INVOICE",
    ).order_by("-created_on")
    active_quotes = Document.objects.filter(
        created_by=request.user, status="ACCEPTED", document_type="QUOTE"
    ).order_by("-created_on")

    # Calculate invoice balance
    if active_invoices:
        # Calculate the total payments for each invoice
        for invoice in active_invoices:
            total_payments = sum(payment.subtotal for payment in invoice.payments.all())
            invoice_balance = invoice.total_amount - total_payments
    # Calculate paid invoices
    paid_invoices = Document.objects.filter(
        created_by=request.user,
        document_type='INVOICE',
        status='PAID',
    ).order_by("-created_on")
    if paid_invoices:
        for invoice in paid_invoices:
            revenue = sum(p.subtotal for p in invoice.payments.all())
      
    # Get start_date and end_date for last 30 days
    end_date =  NOW
    start_date = end_date - timezone.timedelta(days=30)
    # Get new customers in the last 30 days 
    new_customer_count = get_business_new_customers(business, start_date, end_date)
    # Calculate monthly_percentage_change
    from sales.utils import monthly_revenue_percentage_change
    monthly_percentage_change = monthly_revenue_percentage_change(
        request.user, start_date, end_date
    )
    # Calculate quotes conversion rate
    from sales.utils import calculate_quotes_conversion_rate
    quotes_conversion_rate = calculate_quotes_conversion_rate(
        request.user, start_date, end_date
    )
    context = {
        "tpin": business.tax_id_number,
        "revenue": revenue if 'revenue' in locals() else 0,
        "available_balance": float(available_balance),
        "invoice_balance": invoice_balance if 'invoice_balance' in locals() else 0,
        "pending_invoices_count": len(active_invoices) if 'active_invoices' in locals() else 0,
        "active_quotes_count": len(active_quotes),
        "new_customer_count": new_customer_count if new_customer_count else 0,
        "monthly_percentage_change": monthly_percentage_change if monthly_percentage_change else 0,
        "quotes_conversion_rate": quotes_conversion_rate if quotes_conversion_rate else 0,
    }

    return render(request, "sales/dashboard.html", context)


def download_receipt(request, pk):
    transaction = Transaction.objects.get(id=pk)
    business = get_business_profile(transaction.owner)
    receipt_type = 'Original'
    receipt_date = transaction.created_on
    report_generated_time = NOW
    if report_generated_time > receipt_date:
        receipt_type = 'Copy'
    context = {
        "receipt_type": receipt_type,
        "transaction": transaction,
        "business": business,
        "report_generated_time": report_generated_time
    }
    return render(request, "receipt_template.html", context)

@custom_login_required
def transaction_details_view(request, reference):
    transaction = get_object_or_404(Transaction, id=reference)
    url = reverse("quickquote:download_receipt", args=[transaction.id])
    receipt_url = request.build_absolute_uri(
        f"http://localhost:8000{url}"
    )
    context = {
        "transaction": transaction,
        "receipt_url": receipt_url,
        "receipt_type": 'Original',
    }
    return render(request, "sales/payment/transaction_details.html", context)


@custom_login_required
def transaction_history_view(request):
    business = get_business_profile(request.user)
    
    transactions_list = Transaction.objects.filter(
        owner=request.user).order_by("-created_on")
    paginator = Paginator(transactions_list, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    context = {
        "unique_id": business.unique_id,
        "transactions": transactions,
    }
    return render(
        request,
        "sales/payment/transaction_history.html",
        context,
    )

@custom_login_required
def transaction_report_view(request):
    if request.method == "POST":
        start_date = request.POST.get("start_date")
        end_date = request.POST.get("end_date")
        business = get_business_profile(request.user)

        # Generate a unique identifier for the report (e.g., using a UUID)
        report_id = generate_reference()

        # Store the report parameters in the session or a temporary storage
        request.session["report_params"] = {
            "start_datetime": start_date,
            "end_datetime": end_date,
            "business_id": business.unique_id,
            "report_id": report_id.lower(),
        }

        # Return the URL to download the report
        success_url = reverse("quickquote:download_report")
        return JsonResponse({"success": True, "success_url": success_url})

    elif request.method == "GET":
        # Retrieve the report parameters from the session
        report_params = request.session.get("report_params", {})
        if not report_params:
            return HttpResponse("Report not found", status=404)

        start_date = report_params["start_datetime"]
        end_date = report_params["end_datetime"]

        # Convert str dates to Datetime objects
        start_datetime = timezone.make_aware(
            timezone.datetime.strptime(start_date, "%Y-%m-%d")
        )
        end_datetime = timezone.make_aware(
            timezone.datetime.strptime(end_date, "%Y-%m-%d")
        )

        # Fetch the business and transactions
        business = get_object_or_404(Businesse, unique_id=report_params["business_id"])
        transactions = Transaction.objects.filter(
            owner=request.user, created_on__range=[start_datetime, end_datetime]
        ).order_by("-created_on")

        # Generate the PDF
        period = [start_date, end_date]
        pdf = generate_transactions_statement_pdf(business, transactions, period=period)
        response = HttpResponse(pdf, content_type="application/pdf")
        report_id = report_params["report_id"]
        response["Content-Disposition"] = f'attachment; filename="{report_id}.pdf"'

        # Clear the session data after the report is generated
        if "report_params" in request.session:
            del request.session["report_params"]

        return response


@custom_login_required
def generate_receipt(request, pk):
    document = get_object_or_404(InvoicePayment, id=pk)
    business = get_business_profile(request.user)
    # Generate the PDF
    pdf = generate_pdf_receipt(business, document)
    # Create a document download count
    DocumentDownload.objects.create(
        content_object=document,
        user=request.user,
    )
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{document.reference_number}.pdf"'

    return response


def generate_document(request, pk):
    """
    Generates a PDF document for the given document ID.
    """
    document = get_object_or_404(Document, id=pk)
    doc_number = document.document_number
    creator = document.created_by
    business = get_business_profile(creator)
    pdf = generate_pdf_document(business, document)
    # Create a document download count
    DocumentDownload.objects.create(
        content_object=document,
        user=request.user,
    )
    # Create a PDF response
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{doc_number}.pdf"'

    return response


def document_reports(request):
    """
    Gets the data to generate reports for a business
    for all documents(Invoices, receipts)
    """
    return render(request, 'sales/document/document_reports.html')

@custom_login_required
def generate_pdf(request, unique_id):
    """
    Generates a store's QR Code in PDF format with centered content and larger QR code.
    """
    # Fetch the business from the database
    try:
        business = Businesse.objects.get(unique_id=unique_id)
    except Businesse.DoesNotExist:
        return HttpResponse("Store not found", status=404)

    # Create a file-like buffer to receive PDF data
    buffer = io.BytesIO()

    # Create the PDF object, using the buffer as its "file"
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Define vertical offsets and calculate center positions
    text_y_offset = 50
    qr_size = 4 * inch  # Increase QR code size
    qr_x = (width - qr_size) / 2
    qr_y = height / 2 - qr_size / 2

    # Draw the header text
    header_y = height - 100
    p.drawCentredString(width / 2, header_y, "SCAN Me")
    p.drawCentredString(width / 2, header_y - text_y_offset, f"Pay with Momo")
    p.drawCentredString(
        width / 2,
        header_y - 2 * text_y_offset,
        f"{business.name} {business.unique_id}",
    )
    p.drawCentredString(width / 2, header_y - 3 * text_y_offset, "lipila.tech/lws")

    # Generate the QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    payment_url = request.build_absolute_uri(
        f"https://lbs.lipila.tech/lbs/payments/{unique_id}/?send-to={business.name}"
    )
    qr.add_data(payment_url)
    qr.make(fit=True)
    img = qr.make_image(fill="black", back_color="white")

    # Save the QR code image to a buffer
    qr_buffer = io.BytesIO()
    img.save(qr_buffer)
    qr_buffer.seek(0)

    # Use ImageReader to handle the BytesIO object
    qr_image = ImageReader(qr_buffer)

    # Draw the QR code on the PDF
    p.drawImage(qr_image, qr_x, qr_y, qr_size, qr_size)

    # Close the PDF object cleanly
    p.showPage()
    p.save()

    # Get the value of the BytesIO buffer and write it to the response
    buffer.seek(0)
    return FileResponse(
        buffer, as_attachment=True, filename=f"{business.name}_qr_code.pdf"
    )


@custom_login_required
def billing_view(request):
    unique_id = request.session.get("unique_id")
    business = Businesse.objects.get(unique_id=unique_id)
    from_date = NOW
    # define a date a  month from now
    to_date = NOW + timezone.timedelta(days=30)
    invoice, created = Bill.objects.get_or_create(
        bill_to=business,
        defaults = {
                'bill_to':business,
                'from_date': from_date,
                'to_date': to_date,
                'tax':16,
                'reference': 'Platform Fees',
            }
        )
    content_type = ContentType.objects.get_for_model(Bill)
    if created:
        invoice = Bill.objects.get(bill_to=business)
        DocumentItem.objects.create(
                        content_type=content_type,
                        object_id=invoice.id,
                        name='platform fee',
                        description='platfrom costs',
                        quantity=1,
                        unit_price=0,
                    )
    tax_amount = calculate_vat(net_amount=invoice.total_amount, vat_rate=16)
    context = {
        "business": business,
        "invoice": invoice,
        'tax_amount': tax_amount['vat_amount'],
        'net_amount': tax_amount['net_amount'],
        'total_price': tax_amount['total_price'],
    }
    return render(request, "sales/payment/billing.html", context)


@custom_login_required
def discounts_view(request):
    business = get_business_profile(request.user)
    discounts = LipilaPromotionDiscount.objects.filter(business=business)
    context = {
        "discounts": discounts,
    }
    return render(request, "sales/payment/discounts_info.html", context)
