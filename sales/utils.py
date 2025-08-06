from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.template.loader import render_to_string
from django.utils.timezone import now
from weasyprint import HTML, CSS
import os
from commanddesk.utils import calculate_vat
from commanddesk.models import DocumentDownload, InvoicePayment, Customer, Document


def calculate_quotes_conversion_rate(business, start_date=None, end_date=None):
    """
    Calculate the conversion rate of quotes to invoices for a business within a specified date range.

    Args:
        business (Businesse): The business entity.
        start_date (datetime, optional): The start date of the range. Defaults to None.
        end_date (datetime, optional): The end date of the range. Defaults to None.

    Returns:
        float: The conversion rate as a percentage.
    """
    filters = {'created_by': business, 'document_type': 'QUOTE'}
    if start_date:
        filters['created_on__gte'] = start_date
    if end_date:
        filters['created_on__lte'] = end_date

    total_quotes = Document.objects.filter(**filters).count()
    converted_quotes = Document.objects.filter(
        **filters, status='CONVERTED').count()

    if total_quotes == 0:
        return 0.0
    return (converted_quotes / total_quotes)

def get_business_new_customers(business, start_date=None, end_date=None):
    """
    Get new customers for a business within a specified date range.

    Args:
        business (Businesse): The business entity.
        start_date (datetime, optional): The start date of the range. Defaults to None.
        end_date (datetime, optional): The end date of the range. Defaults to None.

    Returns:
        int: The count of new customers.
    """
    filters = {'business': business}
    if start_date:
        filters['created_on__gte'] = start_date
    if end_date:
        filters['created_on__lte'] = end_date

    return Customer.objects.filter(**filters).order_by('created_on').count()


def monthly_revenue_percentage_change(business, start_date, end_date):
    """
    Calculate the percentage change in monthly revenue for a business between two dates.

    Args:
        business (Businesse): The business entity.
        start_date (datetime): The start date of the period.
        end_date (datetime): The end date of the period.

    Returns:
        float: The percentage change in revenue, or None if no previous month data is available.
    """
    from datetime import timedelta
    from dateutil.relativedelta import relativedelta

    if not start_date or not end_date:
        raise ValueError("Both start_date and end_date must be provided.")

    # Ensure start_date is the first day of the month
    start_date = start_date.replace(day=1)
    end_date = end_date.replace(day=1) + relativedelta(months=1) - timedelta(days=1)
    current_month_revenue = InvoicePayment().get_monthly_revenue_for_period(
        business, start_date, end_date)
    
    previous_month_start = start_date.replace(day=1) - timedelta(days=1)
    previous_month_end = previous_month_start.replace(day=1) + relativedelta(months=1) - timedelta(days=1)
    
    previous_month_revenue = InvoicePayment.get_monthly_revenue_for_period(
        business, previous_month_start, previous_month_end)

    # Avoid division by zero
    if previous_month_revenue == 0:
        return None
    return ((current_month_revenue - previous_month_revenue) / previous_month_revenue) * 100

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
