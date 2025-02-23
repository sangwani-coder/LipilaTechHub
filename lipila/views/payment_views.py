from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.conf import settings
from django.urls import reverse
from django.contrib import messages
from decimal import Decimal
import requests
from django.utils import timezone
now = timezone.localtime(timezone.now())

# Custom models
from lipila.utils import apply_discount, get_user_business, update_discount_usage_count
from api.utils import generate_reference
from CommandDesk.decorators import custom_login_required
from CommandDesk.utils import (
    create_transaction,
    update_transaction_status,
    request_withdrawal,
)
from lipila.models import PayLaterFee, PayLaterTransaction
from CommandDesk.models import Invoice, Businesse

# Define api urls
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


def initiate_payment_view(request):
    """
    Get the payment code from the user and return the success and fail urls
    """
    if request.method == "POST":
        payment_code = request.POST.get("payment_code")
        success_url = request.build_absolute_uri(
            reverse("lipila:process_payment", kwargs={"unique_id": payment_code})
        )
        fail_url = request.build_absolute_uri(reverse("lipila:index"))
        data = {
            "success": True,
            "success_url": success_url,
            "fail_url": fail_url,
        }
        return JsonResponse(data)

    if request.method == "GET":
        if request.user.is_authenticated:
            return render(request, "lipila/regular/payment_start_authenticated.html")
        return render(request, "lipila/regular/payment_start.html")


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
                request, "Invalid Code!. Please check the code and try again."
            )
            return render(request, "lipila/regular/payment_start.html")
        context = {
            "customer_discount": customer_discount,
            "min_purchase_amount": min_purchase_amount,
            "max_purchase_amount": max_purchase_amount,
            "discount_type": discount_type,
            "business_name": business.name,
            "unique_id": unique_id,
        }
        return render(request, "lipila/regular/payment_complete.html", context)
    messages.error(request, "Method not allowed")
    return render(request, "lipila/regular/payment_start.html")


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

        success_url = request.build_absolute_uri(reverse("lipila:success"))
        failure_url = request.build_absolute_uri(reverse("lipila:fail"))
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

        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == "mtn" else AIRTEL_API_URL

        owner = related_entity.owner
        # Save the transaction in the business' Collections before applying promo discount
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
        )
        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "pending"
            transaction.save()
            messages.success(request, "Payment Received Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/payment/"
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


@custom_login_required
def pay_later_view(request, unique_id):
    """
    Process the payment and return the status of the payment
    """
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
    return render(request, "lipila/regular/payment_paylater.html", context)


def start_invoice_payment(request):
    success_url = request.build_absolute_uri(reverse("lipila:success"))
    fail_url = request.build_absolute_uri(reverse("lipila:fail"))

    if request.method == "POST":
        invoice_number = request.POST.get("invoice_number")
        try:
            invoice_uuid = Invoice.objects.get(invoice_number=invoice_number).uuid
            success_url = request.build_absolute_uri(
                reverse("invoice_payment", kwargs={"identifier": invoice_uuid})
            )
            return JsonResponse({"success": True, "success_url": success_url})
        except Invoice.DoesNotExist:
            messages.error(request, "Invoice not found.")
            return JsonResponse(
                {
                    "success": False,
                    "fail_url": fail_url,
                    "message": "Invoice not found.",
                }
            )

    return render(request, "lipila/regular/invoice_search.html")


def request_withdraw_view(request):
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
