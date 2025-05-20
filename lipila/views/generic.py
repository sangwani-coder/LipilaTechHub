from django.http import HttpResponse, FileResponse, JsonResponse
from commanddesk.decorators import custom_login_required
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.contenttypes.models import ContentType
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from django.urls import reverse
from django.db.models import Q
from django.utils import timezone
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import requests
import qrcode
import io

now = timezone.localtime(timezone.now())

# Custom modules
from commanddesk.utils import (
    total_amount_collected_for_user,
    update_transaction_status,
    total_costs_for_business,
    recent_activities,
)
from commanddesk.decorators import custom_login_required

from commanddesk.models import Transaction, Document, Businesse, Bill, DocumentItem
from commanddesk.utils import calculate_vat
from lipila.models import  LipilaPromotionDiscount
from lipila.utils import (
    total_payments,
    get_invoices_for_bill_to,
    generate_pdf_receipt, generate_pdf_document,
    get_user_business,
    generate_transactions_statement_pdf,
)
from api.utils import generate_reference

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


def index(request):
    return render(request, "lipila/index.html")


@custom_login_required
def billing_view(request):
    name = request.session.get("business_name")
    unique_id = request.session.get("unique_id")
    business = Businesse.objects.get(unique_id=unique_id)
    owner = User.objects.get(pk=1)
    from_date = now
    # define a date a  month from now
    to_date = now + timezone.timedelta(days=30)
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
    return render(request, "lipila/admin/billing.html", context)


@custom_login_required
def dashboard_view(request):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    # manage staff users, redirect to admin dashboard
    if request.user.is_staff:
        return redirect(reverse("admin_dashboard"))
    business = get_user_business(request.user)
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
            reverse("lipila:consumer_dashboard", kwargs={"user": request.user})
        )

    # Get transactions (Collections, Withdrawals)
    transactions_list = Transaction.objects.filter(
        Q(owner=request.user)
        & Q(status__in=["successful", "pending"])
        & ~Q(transaction_type="disbursement")
    ).order_by("-created_on")
    pending_withdrawals = Transaction.objects.filter(
        Q(owner=request.user) & Q(status="pending") & Q(transaction_type="withdrawal")
    ).order_by("-created_on")
    paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    # Calculate balance dynamically
    total_collections = Transaction.get_total_collections(request.user)
    available_balance = Transaction.get_available_balance(request.user)
    # get time from 01 to 23 hrs
    start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_time = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    total_collected_today = Transaction.get_total_collections_for_period(
        request.user, start_time, end_time
    )
    # Sum all invoice pending amounts total
    invoices = Document.objects.filter(
        created_by=request.user, status="PENDING"
    ).order_by("-created_on")

    pending_collections = 0
    for invoice in invoices:
        pending_collections += invoice.total_amount

    # Payment URL
    payment_url = request.build_absolute_uri(
        f"https://lbs.lipila.tech/lbs/payments/{business.unique_id}/?send-to={business.name}"
    )

    # Get recent activities
    recent_activity = recent_activities(request.user)
    # Convert total costs from Decimal to float for readability
    costs = [round(float(cost), 2) for cost in total_costs_for_business(request.user)]
    # aggregate costs
    # add early withdraw cost k7 if withdraw_balance <=500 else K12
    early_withdraw_cost = 5 if available_balance <= 500 else 12

    costs.append(float(early_withdraw_cost))   # add early withdraw cost to costs
    total_costs = sum(costs)  # sum all costs
    withdraw_balance = float(available_balance) - total_costs,

    customer_discount = 0
    min_purchase_amount = 0
    max_purchase_amount = 0
    discount_value = 0
    if business.discounts.is_active():
        # Set Discounts (if active)
        discount_value = business.discounts.value
        if business.discounts.discount_type == "percentage":
            customer_discount = business.discounts.value / 100
        else:
            customer_discount = (
                business.discounts.value / business.discounts.max_purchases
            )
        min_purchase_amount = business.discounts.min_purchase_amount
        max_purchase_amount = business.discounts.max_purchase_amount

    context = {
        "transactions": transactions,
        "tpin": business.tax_id_number,
        "total_collected": total_collections,
        "total_collected_today": total_collected_today,
        "recent_activity": recent_activity,
        "available_balance": float(available_balance),
        "withdraw_balance": withdraw_balance[0],
        "early_withdraw_cost": early_withdraw_cost,
        "pending_withdrawals": pending_withdrawals,
        "costs": costs,
        "total_costs": total_costs,
        "unique_id": business.unique_id,
        "business_category": business.category,
        "payment_link": payment_url,
        "discount_value": discount_value,
        "pending_collections": pending_collections,
        "customer_discount": customer_discount,
        "min_purchase_amount": min_purchase_amount,
        "max_purchase_amount": max_purchase_amount,
        "discount_type": business.discounts.discount_type,
        "business": business,
    }

    return render(request, "lipila/admin/dashboard.html", context)


@custom_login_required
def sales_dashboard_view(request):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    # manage staff users, redirect to admin dashboard
    if request.user.is_staff:
        return redirect(reverse("admin_dashboard"))
    business = get_user_business(request.user)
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
            reverse("lipila:consumer_dashboard", kwargs={"user": request.user})
        )

    # Get transactions (Collections, Withdrawals)
    transactions_list = Transaction.objects.filter(
        Q(owner=request.user)
        & Q(status__in=["successful", "pending"])
        & ~Q(transaction_type="disbursement")
    ).order_by("-created_on")
    pending_withdrawals = Transaction.objects.filter(
        Q(owner=request.user) & Q(status="pending") & Q(transaction_type="withdrawal")
    ).order_by("-created_on")
    paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    # Calculate balance dynamically
    total_collections = Transaction.get_total_collections(request.user)
    available_balance = Transaction.get_available_balance(request.user)
    # get time from 01 to 23 hrs
    start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_time = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    total_collected_today = Transaction.get_total_collections_for_period(
        request.user, start_time, end_time
    )
    # Sum all invoice pending amounts total
    invoices = Document.objects.filter(
        created_by=request.user, status="PENDING"
    ).order_by("-created_on")

    pending_collections = 0
    for invoice in invoices:
        pending_collections += invoice.total_amount

    # Payment URL
    payment_url = request.build_absolute_uri(
        f"https://lbs.lipila.tech/lbs/payments/{business.unique_id}/?send-to={business.name}"
    )

    # Get recent activities
    recent_activity = recent_activities(request.user)
    # Convert total costs from Decimal to float for readability
    costs = [round(float(cost), 2) for cost in total_costs_for_business(request.user)]
    # aggregate costs
    # add early withdraw cost k7 if withdraw_balance <=500 else K12
    early_withdraw_cost = 5 if available_balance <= 500 else 12

    costs.append(float(early_withdraw_cost))   # add early withdraw cost to costs
    total_costs = sum(costs)  # sum all costs
    withdraw_balance = float(available_balance) - total_costs,

    customer_discount = 0
    min_purchase_amount = 0
    max_purchase_amount = 0
    discount_value = 0
    if business.discounts.is_active():
        # Set Discounts (if active)
        discount_value = business.discounts.value
        if business.discounts.discount_type == "percentage":
            customer_discount = business.discounts.value / 100
        else:
            customer_discount = (
                business.discounts.value / business.discounts.max_purchases
            )
        min_purchase_amount = business.discounts.min_purchase_amount
        max_purchase_amount = business.discounts.max_purchase_amount

    context = {
        "transactions": transactions,
        "tpin": business.tax_id_number,
        "total_collected": total_collections,
        "total_collected_today": total_collected_today,
        "recent_activity": recent_activity,
        "available_balance": float(available_balance),
        "withdraw_balance": withdraw_balance[0],
        "early_withdraw_cost": early_withdraw_cost,
        "pending_withdrawals": pending_withdrawals,
        "costs": costs,
        "total_costs": total_costs,
        "unique_id": business.unique_id,
        "business_category": business.category,
        "payment_link": payment_url,
        "discount_value": discount_value,
        "pending_collections": pending_collections,
        "customer_discount": customer_discount,
        "min_purchase_amount": min_purchase_amount,
        "max_purchase_amount": max_purchase_amount,
        "discount_type": business.discounts.discount_type,
    }

    return render(request, "lipila/sales/dashboard.html", context)

def consumer_dashboard_view(request, user):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    user = User.objects.get(username=user)
    if user.investor_profile:
        return redirect(reverse("investment:investor_dashboard"))
    business = get_user_business(request.user)

    if business:
        return redirect(reverse("lipila:dashboard"))
    payments_list = Transaction.objects.filter(payer=user).order_by("-created_on")
    paginator = Paginator(payments_list, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    payments = paginator.get_page(page_number)
    try:
        credit_limit = user.pay_later_account.credit_limit
        available_credit = user.pay_later_account.available_credit
        outstanding_balance = user.pay_later_account.outstanding_balance

    except User.pay_later_account.RelatedObjectDoesNotExist:
        credit_limit = 0
        available_credit = 0
        outstanding_balance = 0
        
    context = {
        "payments": payments,
        "pay_later_limit": credit_limit,
        "available_credit": available_credit,
        "outstanding_balance": outstanding_balance,
        "total_payments": total_payments(user),
    }
    return render(request, "lipila/regular/dashboard.html", context)


def get_client_name(request):
    """
    Retrieves the client name based on the provided store code.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        JsonResponse: A JSON response containing the client name or an empty string if not found.
    """
    if request.method == "GET":
        unique_id = request.GET.get("unique_id")
        try:
            client = Businesse.objects.get(unique_id=unique_id)
            return JsonResponse(client.owner.username, safe=False)
        except Businesse.DoesNotExist:
            return JsonResponse("Invalid Store Id", safe=False, status=404)
    else:
        return JsonResponse({"error": "Invalid request method."}, status=405)


@custom_login_required
def discounts_view(request):
    business = get_user_business(request.user)
    discounts = LipilaPromotionDiscount.objects.filter(business=business)
    context = {
        "discounts": discounts,
    }
    return render(request, "lipila/admin/discounts_info.html", context)


def download_receipt(request, pk):
    transaction = Transaction.objects.get(id=pk)
    business = get_user_business(transaction.owner)
    receipt_type = 'Original'
    receipt_date = transaction.created_on
    report_generated_time = now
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
    url = reverse("lipila:download_receipt", args=[transaction.id])
    receipt_url = request.build_absolute_uri(
        f"http://localhost:8000{url}"
    )
    context = {
        "transaction": transaction,
        "receipt_url": receipt_url,
        "receipt_type": 'Original',
    }
    return render(request, "lipila/admin/transaction_details.html", context)


@custom_login_required
def transaction_history_view(request):
    business = get_user_business(request.user)
    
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
        "lipila/admin/transaction_history.html",
        context,
    )

@custom_login_required
def transaction_report_view(request):
    if request.method == "POST":
        start_date = request.POST.get("start_date")
        end_date = request.POST.get("end_date")
        business = get_user_business(request.user)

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
        success_url = reverse("lipila:download_report")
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


# @custom_login_required
def generate_receipt(request, pk, receipt_type):
    transaction = get_object_or_404(Transaction, id=pk)
    business = get_user_business(request.user)
    pdf = generate_pdf_receipt(business, transaction, receipt_type)
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="receipt_{pk}.pdf"'

    return response


def generate_document(request, pk):
    """
    
    """
    document = get_object_or_404(Document, id=pk)
    doc_number = document.document_number
    creator = document.created_by
    business = get_user_business(creator)
    pdf = generate_pdf_document(business, document)
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{doc_number}.pdf"'

    return response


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
def help_view(request):
    return render(request, "lipila/info/help.html")


def terms_view(request):
    return render(request, "lipila/info/terms.html")


def privacy_policy_view(request):
    return render(request, "lipila/info/privacy.html")

def cookie_policy_view(request):
    return render(request, "lipila/info/cookies.html")


def about_services_view(request):
    return render(request, "lipila/info/services.html")


