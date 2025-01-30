from django.http import HttpResponse
import qrcode
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from django.http import FileResponse
from .utils import get_user_business
import io
from .forms import UserRegistrationForm, BusinesseForm
from CommandDesk.utils import (
    total_amount_collected_for_user,
    total_withdrawn_for_user,
    total_collected_for_user,
    create_transaction,
    initiate_withdrawal,
    update_transaction_status,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from CommandDesk.models import Collection, Withdrawal, Balance, Invoice
from .models import Businesse, UserPayLaterAccount, PayLaterTransaction, PayLaterFee
from django.core.paginator import Paginator
from django.shortcuts import render, redirect
from django.http import JsonResponse
import requests
from django.http import JsonResponse
from api.utils import generate_reference
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .utils import apply_discount, total_payments, get_invoices_for_bill_to
from decimal import Decimal
from django.utils import timezone
now = timezone.localtime(timezone.now())


import uuid
# Define your API endpoints
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


def register_consumer(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            UserPayLaterAccount.objects.create(user=user, credit_limit=0)
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("lipila:consumer_dashboard", user=request.user)
        else:
            messages.error(request, "Invalid form data. Please try again.")
            form = UserRegistrationForm()
            return render(request, "accounts/register.html", {"form": form})
    else:
        form = UserRegistrationForm()
    return render(request, "accounts/register.html", {"form": form})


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
    

def register_user(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            login(request, user)
            return redirect("lipila:register_business")
    else:
        form = UserRegistrationForm()
    return render(request, "accounts/register_user.html", {"form": form})


def register_business(request):
    if request.method == "POST":
        form = BusinesseForm(request.POST)
        if form.is_valid():
            business = form.save(commit=False)
            business.owner = request.user
            business.save()
            messages.success(request, "Business account created successfully.")
            return redirect("lipila:dashboard", user=request.user)
    else:
        form = BusinesseForm()
    return render(request, "accounts/register_business.html", {"form": form})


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


def index(request):
    request.session.clear()
    return render(request, "lipila/index.html")


def login_view(request):
    
    if request.method == "POST":
        username_or_email = request.POST.get("username_or_email")
        password = request.POST.get("password")

        # Try authenticating with username or email
        user = authenticate(request, username=username_or_email, password=password)

        if user is None:
            # If no user is found with the username, try email authentication
            from django.contrib.auth.models import User

            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(
                    request, username=user_obj.username, password=password
                )
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            messages.success(
                request,
                "Successfully logged in. Welcome to Lipila online Bill Collection",
            )
            try:
                UserPayLaterAccount.objects.get(user=user)
                success_url = request.build_absolute_uri(reverse("lipila:consumer_dashboard", kwargs={"user": user.username}))
            except UserPayLaterAccount.DoesNotExist:
                success_url = request.build_absolute_uri(reverse("lipila:dashboard", kwargs={"user": user.username}))
            data = {
                'success_url': success_url,
                'success': True
            }
            return JsonResponse(data)
        else:
            fail_url = requests.build_absolute_uri(reverse("lipila:login"))
            data = {
                'fail_url': fail_url,
                'success': False
            }
            return JsonResponse(data)
            messages.error(request, "Invalid credentials. Please try again.")

    return render(request, "accounts/login.html")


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
def help_view(request):
    
    return render(request, "lipila/info/help.html")


def logout_view(request):
    # Logout the user and redirect to the login page
    logout(request)
    return redirect(reverse("lipila:login"))


def terms_view(request):
    return render(request, "lipila/info/terms.html")


def privacy_policy_view(request):
    return render(request, "lipila/info/privacy.html")


def mobile_money_payment_view(request, unique_id):
    if request.method == "GET":
        try:
            business = Businesse.objects.get(unique_id=unique_id)
            request.session["business_name"] = business.name
            request.session["unique_id"] = business.unique_id
            if business.discounts.is_active:
                customer_discount = business.discounts.value / business.discounts.max_purchases
                min_purchase_amount = business.discounts.min_purchase_amount
        except Businesse.DoesNotExist:
            messages.error(request, "Invalid Code!. Please check the code and try again.")
            return render(request, "lipila/regular/payment_start.html")
    context = {
        "customer_discount": customer_discount,
        "min_purchase_amount": min_purchase_amount,
    }
    return render(request, "lipila/regular/payment_complete.html", context)


@login_required
def pay_later_view(request, unique_id):
    success_url = request.build_absolute_uri(reverse("lipila:success"))
    fail_url = request.build_absolute_uri(reverse("lipila:fail"))
    
    # Fetch business and user credit details
    try:
        business = get_object_or_404(Businesse, unique_id=unique_id)
    except Businesse.DoesNotExist:
            messages.error(request, "Invalid Code!. Please check the code and try again.")
            return render(request, "lipila/regular/payment_start.html")
    user_account = request.user.pay_later_account
    user_balance = user_account.available_credit
    business_available_credit = business.pay_later_settings.available_credit

    # set processing fee
    fee = PayLaterFee.objects.first().fixed_amount

    if request.method == "POST":
        try:
            # Get and validate the payment amount
            amount = Decimal(request.POST.get('amount', '0'))
            if amount <= 0:
                raise ValueError("Invalid payment amount.")
        except (ValueError, TypeError):
            messages.error(request, "Invalid amount provided.")
            return JsonResponse({"success": False, "message": "Invalid amount provided.", "fail_url": fail_url})

        # Ensure both user and business have sufficient credit
        if amount > user_balance:
            messages.error(request, "Insufficient credit available for your account.")
            return JsonResponse({"success": False, "message": "Insufficient user credit.", "fail_url": fail_url})
        
        if amount > business_available_credit:
            messages.error(request, "The store has insufficient credit available.")
            return JsonResponse({"success": False, "message": "Insufficient business credit.", "fail_url": fail_url})

        # Process payment and save transaction
        if user_account.available_credit >= amount:
            user_account.available_credit -= amount
            user_account.outstanding_balance += (amount + fee)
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
            request,
            business.owner,
            business,
            amount,
            request.user.kyc_data.mobile_money_number,
            transaction_id,
            description="Pay Later",
            transaction_type="payment",
            collection_type="lpl",
            )
        transaction.save()

        messages.success(request, "Payment received successfully.")
        return JsonResponse({"success": True, "message": "Payment received successfully.", "success_url": success_url})

    # For GET request, render payment page
    request.session['unique_id'] = unique_id
    context = {
        'pay_later_limit': user_account.credit_limit,
        'business_name': business.name,
        'available_credit': user_account.available_credit,
        'unique_id': business.unique_id,
        'business_available_credit': business_available_credit,
        'fee': fee,
    }
    return render(request, "lipila/regular/payment_paylater.html", context)


def start_invoice_payment(request):
    success_url = request.build_absolute_uri(reverse("lipila:success"))
    fail_url = request.build_absolute_uri(reverse("lipila:fail"))

    if request.method == "POST":
        invoice_number = request.POST.get("invoice_number")
        try:
            invoice_uuid = Invoice.objects.get(invoice_number=invoice_number).uuid
            success_url = request.build_absolute_uri(reverse("invoice_payment", kwargs={"identifier": invoice_uuid}))
            return JsonResponse({"success": True, "success_url": success_url})
        except Invoice.DoesNotExist:
            messages.error(request, "Invoice not found.")
            return JsonResponse({"success": False, "fail_url": fail_url, "message": "Invoice not found."})

    return render(request, "lipila/regular/invoice_search.html")

def start_payment_view(request):
    """
    Handles the start of a payment transaction.
    """
    if request.method == "POST":
        payment_code = request.POST.get('payment_code')
        
        if request.POST.get('momo_pay'):
            success_url = request.build_absolute_uri(reverse("lipila:mobile_money_payment", kwargs={"unique_id": payment_code}))
        else:
            success_url = request.build_absolute_uri(reverse("lipila:pay_later", kwargs={"unique_id": payment_code}))

        fail_url = request.build_absolute_uri(reverse("lipila:index"))
        data = {
            'success': True,
            'success_url': success_url
        }

        return JsonResponse(data)

    if request.method == "GET":
        if request.user.is_authenticated:
            return render(request, "lipila/regular/payment_start_authenticated.html")
        return render(request, "lipila/regular/payment_start.html")
    

def submit_payment_view(request):
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        unique_id = request.session["unique_id"]
        description = request.POST.get("description")
        user_reference_id = generate_reference()

        # Get the owner of the store

        success_url = request.build_absolute_uri(reverse("lipila:success"))
        failure_url = request.build_absolute_uri(reverse("lipila:fail"))
        try:
            related_entity = Businesse.objects.get(unique_id=unique_id)
        except (Businesse.DoesNotExist):
            messages.error(request, "Store not found.")
            return render(request, "failed.html", status=404)

        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == "mtn" else AIRTEL_API_URL

        owner = related_entity.owner
        transaction = create_transaction(request,
            owner, related_entity, amount, mobile_number, user_reference_id, description
        )
        # Apply discount if available
        updated_total, discount_value, applied = apply_discount(related_entity, Decimal(amount))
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
        )
        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "processing"
            transaction.save()
            messages.success(request, "Payment Received Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/payment/"
            )
            if payment_status_response.status_code == 200:
                status_update = payment_status_response.json().get("message")
                update_transaction_status(
                    transaction.reference, status_update
                )
                data = {
                    "message": "Payment received successfully.",
                    "success": True,
                    "success_url": success_url,
                }
            return JsonResponse(data, status=200)
        else:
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


def withdraw(request):
    if request.method == "POST":
        user = request.user
        amount = request.POST.get("amount")
        account = request.POST.get("account")
        reference = generate_reference()

        withdrawal = initiate_withdrawal(user, amount, account, reference)
        if withdrawal:
            messages.success(request, "Withdrawal initiated successfully.")
            return render(request, "success.html")
        messages.error(request, "Transaction failed")
        return render(request, "failed.html")


def about_paylater_view(request):
    return render(request, "lipila/info/about_paylater.html")

def about_paynow_view(request):
    return render(request, "lipila/info/about_paynow.html")

def about_cloudbillcollection_view(request):
    return render(request, "lipila/info/about_cloudbillcollection.html")

def about_debt_repayment_view(request):
    return render(request, "lipila/info/about_debt_repayment.html")
