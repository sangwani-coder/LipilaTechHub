from django.http import HttpResponse, FileResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse
from django.contrib import messages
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
from CommandDesk.utils import (
    total_amount_collected_for_user,
    total_withdrawn_for_user,
    total_collected_for_user,
    update_transaction_status,
)

from CommandDesk.models import Collection, Withdrawal, Balance
from lipila.models import Businesse
from lipila.utils import total_payments, get_invoices_for_bill_to, get_user_business
from api.utils import generate_reference

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


def index(request):
    request.session.clear()
    return render(request, "lipila/index.html")


@login_required
def dashboard_view(request, user):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    
    business = get_user_business(request.user)

    if business:
        # Set business information in the session
        request.session["business_name"] = business.name
        request.session["unique_id"] = business.unique_id
        request.session['business_category'] = business.category
    else:
        return redirect(reverse("lipila:consumer_dashboard", kwargs={'user': request.user}))

    transactions_list = Collection.objects.filter(
    Q(owner=request.user) & (Q(status="successful") | Q(status="processing") | Q(status="pending"))
    ).order_by("-created_at")
    paginator = Paginator(transactions_list, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    # Toal Withdraw
    withdraw_list = Withdrawal.objects.filter(
        Q(owner=request.user) & (Q(status="successful")
        | Q(status="processing")
        | Q(status="pending"))
    ).order_by("-created_at")
    paginator = Paginator(withdraw_list, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    withdraws = paginator.get_page(page_number)
    # Get total collections and balance for the current user
    try:
        total_collections = Balance.objects.get(user=request.user).total_collections
        available_balance = Balance.objects.get(user=request.user).available_balance
    except Balance.DoesNotExist:
        total_collections = 0
        available_balance = 0

    total_withdrawn = total_withdrawn_for_user(request.user, "all")
    total_withdrawn_today = total_withdrawn_for_user(request.user, "today")
    collected_today = total_amount_collected_for_user(request.user, "today")
    total_bills = total_collected_for_user(request.user)
    payment_url = request.build_absolute_uri(
        f"http://localhost:8000/biz/bill/payment/momo/{business.unique_id}/?business={business.name}"
    )

    # Calculate the processing fee (3% of total collections)
    processing_fee = float(total_collections) * 0.03

    # Platform fee (fixed K10)
    platform_fee = 10

    # Total bill
    total_bill = processing_fee + platform_fee

    if business.discounts.is_active:
        customer_discount = business.discounts.value / business.discounts.max_purchases
        min_purchase_amount = business.discounts.min_purchase_amount

    context = {
        "transactions": transactions,
        "tpin": business.tax_id_number,
        "withdraws": withdraws,
        "total_collected": total_collections,
        "collected_today": collected_today,
        "total_bills": total_bills,
        "available_balance": available_balance,
        "total_costs": total_bill,
        "unique_id": business.unique_id,
        "business_category": business.category,
        "payment_link": payment_url,
        "discount_value": business.discounts.value,
        "customer_discount": customer_discount,
        "min_purchase_amount": min_purchase_amount,
    }
    return render(request, "lipila/admin/dashboard.html", context)


def consumer_dashboard_view(request, user):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    user = User.objects.get(username=user)
    payments_list = Collection.objects.filter(payer=user)
    paginator = Paginator(payments_list, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    payments = paginator.get_page(page_number)
    context =  {
        'payments': payments,
        'pay_later_limit': user.pay_later_account.credit_limit,
        'available_credit': user.pay_later_account.available_credit,
        'outstanding_balance': user.pay_later_account.outstanding_balance,
        'total_payments': total_payments(user)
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


@login_required
def billing_view(request):
    name = request.session.get("business_name")
    unique_id = request.session.get("unique_id")
    # Get total collections for the current user
    total_collections = total_amount_collected_for_user(request.user, "all")
    # Calculate the processing fee (3% of total collections)
    processing_fee = float(total_collections) * 0.03

    # Platform fee (fixed K10)
    platform_fee = 10

    # Total bill
    total_bill = processing_fee + platform_fee

    # Pass context to template
    context = {
        "total_collections": total_collections,
        "processing_fee": processing_fee,
        "platform_fee": platform_fee,
        "total_bill": total_bill,
        "name": name,
        "unique_id": unique_id,
    }
    return render(request, "lipila/admin/billing.html", context)


@login_required
def transaction_history_view(request):
    business = get_user_business(request.user)

    transactions_list = Collection.objects.filter(
    Q(owner=request.user) & (Q(status="successful") | Q(status="processing") | Q(status="pending"))
    ).order_by("-created_at")
    
    pending_transactions_list = Collection.objects.filter(
        Q(owner=request.user) & (Q(status="processing") & Q(status="failed"))
    ).order_by("-created_at")

    paginator = Paginator(transactions_list, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    # Check the status of each transaction
    for transaction in pending_transactions_list:
        payment_status_response = requests.get(f"{STATUS_URL}/{transaction.reference}/payment/")
        if payment_status_response.status_code == 200:
            status_update = payment_status_response.json().get("message")
            update_transaction_status(transaction.reference, status_update)

    context = {
        "unique_id": business.unique_id,
        "transactions": transactions,
    }
    return render(
        request,
        "lipila/admin/transaction_history.html",
        context,
    )


@login_required
def list_user_invoices(request):
    """
    List all the invoices billed to the user.
    """
    try:
        bill_to_object = Businesse.objects.get(owner=request.user)
    except Businesse.DoesNotExist:
        bill_to_object = User.objects.get(id=request.user.id)
    invoices = get_invoices_for_bill_to(bill_to_object)
    
    context = {
        "invoices": invoices,
    }
    try:
        request.session['business_name']
        return render(request, "lipila/admin/invoices_list.html", context)
    except KeyError:
        return render(request, "lipila/regular/invoices_list.html", context)


@login_required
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
    p.drawCentredString(width / 2, header_y - 3 * text_y_offset, "lipila.tech/biz")

    # Generate the QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    payment_url = request.build_absolute_uri(
        f"http://localhost:8000/biz/bill/payment/momo/{unique_id}/?business={business.name}"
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

@login_required
def help_view(request):
    return render(request, "lipila/info/help.html")

def terms_view(request):
    return render(request, "lipila/info/terms.html")

def privacy_policy_view(request):
    return render(request, "lipila/info/privacy.html")

def about_paylater_view(request):
    return render(request, "lipila/info/about_paylater.html")

def about_paynow_view(request):
    return render(request, "lipila/info/about_paynow.html")

def about_cloudbillcollection_view(request):
    return render(request, "lipila/info/about_cloudbillcollection.html")

def about_debt_repayment_view(request):
    return render(request, "lipila/info/about_debt_repayment.html")
