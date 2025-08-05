import os
from django.utils.timezone import now
from django.db.models import Sum, F
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.contrib.contenttypes.models import ContentType
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.models import User
import json
from weasyprint import HTML, CSS
from decimal import Decimal

from commanddesk.utils import calculate_vat
from commanddesk.models import (
    Document, Transaction, Businesse, Customer, DocumentDownload, InvoicePayment)
from .models import PayLaterTransaction, LipilaPromotionDiscount


def get_total_costs(business):
    """
    Retrieves the total costs of all transactions dynamically.
    """
    transactions = Transaction.objects.filter(business=business)

    total_collection_fees = sum(tx.calculate_collection_fee()
                                for tx in transactions)
    total_disbursement_fees = sum(
        tx.calculate_disbursement_fee() for tx in transactions)
    total_platform_fees = sum(tx.calculate_platform_fee()
                              for tx in transactions)
    total_transfer_fees = sum(tx.calculate_transfer_fee()
                              for tx in transactions)

    return {
        "total_collection_fees": total_collection_fees,
        "total_disbursement_fees": total_disbursement_fees,
        "total_platform_fees": total_platform_fees,
        "total_transfer_fees": total_transfer_fees,
        "total_cost": total_collection_fees + total_disbursement_fees + total_platform_fees + total_transfer_fees
    }


def get_bill_to_object(bill_to_id):
    """
    Utility function to retrieve the correct bill_to object.
    """
    # Define the potential models that can be a bill_to
    bill_to_models = [Customer, Businesse]

    for model in bill_to_models:
        try:
            return get_object_or_404(model, id=bill_to_id)
        except Http404:
            continue
    raise Http404("No matching customer or business found.")


def get_invoices_for_bill_to(bill_to_object):
    """
    Retrieve invoices billed to user
    """
    content_type = ContentType.objects.get_for_model(bill_to_object.__class__)
    return Document.objects.filter(
        bill_to_content_type=content_type,
        bill_to_object_id=bill_to_object.id
    )


def total_payments(user):
    """
    Get the total amount of payments made by a user.
    Args:
        user: User instance.
    Returns:
        Decimal.
    """
    try:
        return user.payouts.aggregate(total=Sum('amount'))['total'] or 0
    except User.payouts.RelatedObjectDoesNotExist:
        return 0


def can_business_offer_credit(business, amount):
    settings = business.pay_later_settings
    total_credit_used = PayLaterTransaction.objects.filter(
        business=business,
        status='PENDING'
    ).aggregate(total=Sum('amount'))['total'] or 0
    return total_credit_used + amount <= settings.max_credit_limit


def can_user_purchase(user, amount):
    account = user.pay_later_account
    return account.available_credit >= amount


def create_pay_later_transaction(user, business, amount):
    if not can_user_purchase(user, amount):
        raise ValueError("Insufficient credit limit.")
    if not can_business_offer_credit(business, amount):
        raise ValueError("Business credit limit exceeded.")

    transaction = PayLaterTransaction.objects.create(
        user=user,
        business=business,
        amount=amount
    )
    user.pay_later_account.outstanding_balance += amount
    user.pay_later_account.save()
    return transaction


def repay_credit(user, amount):
    account = user.pay_later_account
    if amount > account.outstanding_balance:
        raise ValueError("Repayment amount exceeds outstanding balance.")
    account.outstanding_balance -= amount
    account.save()


def apply_discount(customer, total_payment):
    """
    Applies a discount to a customer's total payment if eligible.

    Parameters:
        customer (Business): The business for which the discount is being applied.
        total_payment (Decimal): The original total payment amount.

    Returns:
        tuple: (updated_total_payment, discount_value, discount_applied_flag)
    """
    try:
        discount = LipilaPromotionDiscount.objects.get(
            business=customer
        )

        if discount.is_active():
            # Check if the total payment meets the minimum purchase requirement
            if total_payment >= discount.min_purchase_amount and discount.usage_count < discount.max_purchases:
                discount_value = Decimal(0)

                if discount.discount_type == 'percentage':
                    discount_value = (
                        total_payment * discount.value / Decimal(100)).quantize(Decimal('0.01'))
                elif discount.discount_type == 'fixed':
                    discount_value = discount.value

                # Ensure the discount does not exceed the total payment
                discount_value = min(discount_value, total_payment)

                # Calculate the new total payment after applying the discount
                updated_total = total_payment - discount_value

                return updated_total, discount, True
        return total_payment, Decimal(0), False
    except LipilaPromotionDiscount.DoesNotExist:
        return total_payment, Decimal(0), False


def update_discount_usage_count(discount):
    """
    Update the discount usage count atomically

    Args:
        discount: LipilaPromotioanDiscount object.
    """
    discount = LipilaPromotionDiscount.objects.get(id=discount.id)
    discount.usage_count += 1
    discount.save()
    discount.refresh_from_db()


def get_user_business(user):
    """
    Fetch the business associated with a user.
    Returns:
        BusinessEntity instance if it exists, None otherwise options[Business, School, LoanVendor.
    """
    business_models = [Businesse]
    for model in business_models:
        try:
            return model.objects.get(owner=user)
        except model.DoesNotExist:
            continue
    return None


def get_business_new_customers(business, start_date=None, end_date=None):
    """
    Get new customers for a business within a specified date range.

    Args:
        business (Businesse): The business entity.
        start_date (datetime, optional): The start date of the range. Defaults to None.
        end_date (datetime, optional): The end date of the range. Defaults to None.

    Returns:
        QuerySet: Customers who registered within the specified date range.
    """
    filters = {'business': business}
    if start_date:
        filters['created_on__gte'] = start_date
    if end_date:
        filters['created_on__lte'] = end_date

    return Customer.objects.filter(**filters).order_by('created_on')


def generate_pdf_receipt(business, document):
    """
    Generate a PDF receipt for a transaction.
    Args:
    business (Businesse): The business entity for which the receipt is generated.
    document (InvoicePayment): The document details to be included in the receipt.

    Returns:
        PDF file.
    """
    content_type = ContentType.objects.get_for_model(document)
    download_count = DocumentDownload.objects.filter(
        content_type=content_type,
        object_id=document.id
    ).count()
    # Convert media URLs to absolute filesystem paths
    if business.logo:
        logo_path = os.path.join(settings.MEDIA_ROOT, business.logo.name)
        business.logo_pdf_path = f"file://{logo_path}"
    else:
        business.logo_pdf_path = os.path.join(
            settings.STATIC_ROOT, 'images/default.jpg')
   
    report_generated_time = now
    # calculate total amount including tax_amount and discount
    total_amount  = document.subtotal + document.tax_amount - document.discount
    context = {
        "business": business,
        "document": document,
        "report_generated_time": report_generated_time,
        'receipt_type': 'Original' if download_count == 0 else 'Copy',
        'download_count': download_count,
        'total_amount': total_amount,  # Use subtotal for receipt total
        'status': 'PAID'
    }
    html = render_to_string("receipt.html", context)
    pdf = HTML(string=html).write_pdf()
    return pdf


def generate_pdf_document(business, invoice, document_type='INVOICE'):
    """
    Generate invoice
    Args:
        business (Businesse): The business entity for which the receipt is generated.
        invoice (Document): The invoice details to be included in the receipt.

    Returns:
        PDF file.
    """
    # calculate VAT
    if invoice.tax_calc_type == 'forward':
        response = calculate_vat(
            net_amount=invoice.total_amount, vat_rate=invoice.tax)
    if invoice.tax_calc_type == 'reverse':
        response = calculate_vat(
            total_price=invoice.total_amount, vat_rate=invoice.tax, mode='reverse')
    discount = 0

    # Convert media URLs to absolute filesystem paths
    if business.logo:
        logo_path = os.path.join(settings.MEDIA_ROOT, business.logo.name)
        business.logo_pdf_path = f"file://{logo_path}"
    else:
        business.logo_pdf_path = os.path.join(
            settings.STATIC_ROOT, 'images/default.jpg')

    terms = invoice.terms
    notes = invoice.notes
    term_sentences = [s.strip() + '.' for s in terms.split('.') if s.strip()]
    note_sentences = [s.strip() + '.' for s in notes.split('.') if s.strip()]
    # check download count
    content_type = ContentType.objects.get_for_model(invoice)
    download_count = DocumentDownload.objects.filter(
        content_type=content_type,
        object_id=invoice.id
    ).count()
    
    if invoice.document_type == 'INVOICE':
        try:
            payments = InvoicePayment.objects.filter(invoice=invoice)
            invoice_balance = sum(p.remaining_balance for p in payments)
        except InvoicePayment.DoesNotExist:
            payments = None
    context = {
        "business": business,
        "invoice": invoice,
        "items": invoice.items.all(),
        "discount": discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
        'terms': term_sentences,
        'notes': note_sentences,
        'invoice_payments': payments if invoice.document_type == 'INVOICE' else None,
        'invoice_balance': invoice_balance if invoice.document_type == 'INVOICE' else None,
        'report_generated_time': now(),
        'download_status': 'Original' if download_count == 0 else 'Copy',
    }
    if document_type == 'RECEIPT':
        html = render_to_string("receipt_download.html", context)
    else:
        html = render_to_string("doc_download.html", context)

    # generate a pdf document that fits A4 page
    pdf = HTML(
        string=html,
        base_url=settings.MEDIA_ROOT,  # Important for relative paths
    ).write_pdf(
        stylesheets=[CSS(string='''
            @page {
                size: A4;
                margin: 0.5in;
            }
        ''')],
        presentational_hints=True,
        optimize_size=('fonts', 'images', 'content'),
        size=('A4', 'portrait'),
        margins={
            'top': '0.5in',
            'right': '0.5in',
            'bottom': '0.5in',
            'left': '0.5in',
        },
        dpi=96,
    )
    return pdf


def generate_transactions_statement_pdf(business, transactions, period=[]):
    """
    Generate a PDF statement for a business's transactions.
    Args:
        business: BusinessEntity instance.
        transactions: QuerySet of Transaction instances.
        period: List containing the start and end dates of the period.
    Returns:
        PDF file.
    """
    report_generated_time = now()
    context = {
        "period": period,
        "report_generated_time": report_generated_time,
        "business": business,
        "transactions": transactions,
    }
    html = render_to_string("transactions_statement_template.html", context)

    # Configure PDF options
    pdf = HTML(string=html).write_pdf(
        stylesheets=[],  # Add custom CSS files if needed
        presentational_hints=True,  # Improve rendering
        optimize_size=('fonts', 'images', 'content'),  # Optimize PDF size
        size=('A4', 'portrait'),  # Set page size
        margins={
            'top': '0.5in',
            'right': '0.5in',
            'bottom': '0.5in',
            'left': '0.5in',
        },
    )
    return pdf
