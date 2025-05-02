# Standard library imports
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.conf import settings
from django.urls import reverse
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Q
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
# Custom models
from api.utils import generate_reference
from lipila.utils import apply_discount, update_discount_usage_count
from lipila.models import PayLaterFee, PayLaterTransaction
from commanddesk.models import Document, Businesse, Transaction
from commanddesk.decorators import custom_login_required
from commanddesk.utils import (
    create_transaction,
    update_transaction_status,
    request_withdrawal,
    process_withdrawal,
)

now = timezone.localtime(timezone.now())

# Define api urls
LIPILA_MTN_ENDPOINT = settings.LIPILA_MTN_ENDPOINT
LIPILA_AIRTEL_ENDPOINT = settings.LIPILA_AIRTEL_ENDPOINT
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


# Collection Views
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

        owner = related_entity.owner
        # Determine the endpoint to call
        if provider == 'airtel_ussd':
            transaction = create_transaction(
            owner, related_entity, amount, mobile_number, user_reference_id, provider, description=description
            )
            return render(request, "lipila/regular/airtel_ussd.html", {"transaction": transaction})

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
        return redirect("lipila:success")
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
    return render(request, "lipila/regular/payment_paylater.html", context)


def start_invoice_payment(request):
    """
    Inititates the payment of an invoice
    """
    success_url = request.build_absolute_uri(reverse("lipila:success"))
    fail_url = request.build_absolute_uri(reverse("lipila:fail"))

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

    return render(request, "lipila/regular/invoice_search.html")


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
    ).order_by("-created_at")
    # Check and update the status of each transaction
    for transaction in pending_transactions_list:
        update_transaction_status(transaction.reference, "disbursement")

    transactions = Transaction.objects.filter(
        transaction_type="disbursement"
    ).order_by("-created_at")
    paginator = Paginator(transactions, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    return render(
        request,
        "lipila/admin/disbursement_transactions.html",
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
        request, "lipila/admin/pending_withdrawals.html", {"withdrawals": withdrawals}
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
            return redirect("lipila:pending_withdrawals")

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
            return redirect("lipila:pending_withdrawals")
        else:
            messages.error(request, "Payment failed! Try again later.")
            transaction.status = "failed"
            transaction.save()
            return redirect("lipila:pending_withdrawals")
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

        success_url = reverse("lipila:success")
        fail_url = reverse("lipila:fail")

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
