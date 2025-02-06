from CommandDesk.decorators import custom_login_required
from django.utils.timezone import now
from django.shortcuts import render
from django.urls import reverse
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from django.shortcuts import redirect
from django.core.paginator import Paginator
from django.db.models import Q
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# Custom modules
from api.models import DisbursementRequest
from api.utils import generate_reference
from CommandDesk.models import Transaction
from CommandDesk.utils import (
    create_transaction,
    update_transaction_status,
    request_withdrawal,
    process_withdrawal,
    )
from lipila.models import Businesse
from lipila.utils import generate_pdf_receipt, get_user_business, save_pos_transaction

# Get the API URLs from the settings
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


@custom_login_required
def disbursement_transactions(request):
    transactions = Transaction.objects.filter(transaction_type="disbursement", status="successful"
    ).order_by("created_at")
    pending_transactions_list = Transaction.objects.filter(transaction_type="disbursement", status="processing"
    ).order_by("-created_at")

    paginator = Paginator(transactions, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    # Check the status of each transaction
    for transaction in pending_transactions_list:
        payment_status_response = DisbursementRequest.objects.get(
            user_reference_id=transaction.reference
        )   
        if payment_status_response:
            status_update = payment_status_response.status
            update_transaction_status(transaction.reference, status_update)
    return render(request, "lipila/admin/disbursement_transactions.html", {"transactions": transactions})


@custom_login_required
def list_pending_withdrawals(request):
    """
    This view lists all pending withdrawals for the business.
    """
    withdrawals = Transaction.objects.filter(
        transaction_type="withdrawal", status="pending"
    )
    return render(request, "lipila/admin/pending_withdrawals.html", {"withdrawals": withdrawals})

@custom_login_required
def approve_withdrawal(request, pk):

    if request.method == "POST":
        withdraw = Transaction.objects.get(pk=pk)
        amount = withdraw.amount
        payer_msisdn = 'merchant'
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
        
        api_url = MTN_API_URL if wallet_type == "mtn" else AIRTEL_API_URL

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
            },
        )

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "processing"
            withdraw.status = "processing"
            withdraw.save()
            transaction.save()
            messages.success(request, f"Payment to  {payee_msisdn} Sent Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/"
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
    if request.method == "POST":
        withdraw = Transaction.objects.get(pk=pk)
        withdraw.status = "failed"
        reason = request.POST.get("reason")
        messages.success(request, f"Success")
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
        unique_id = request.POST.get("unique_id")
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
        api_url = MTN_API_URL if provider == "mtn" else AIRTEL_API_URL

        transaction_id = generate_reference()
        transaction = create_transaction(
            business.owner,
            business,
            amount,
            mobile_number,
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
            },
        )

        success_url = reverse("lipila:success")
        fail_url = reverse("lipila:fail")

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "processing"
            transaction.save()
            messages.success(request, f"Payment to  {business} Sent Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/"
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
    def get(self, request):
        return Response(
            {"message": "Airtel disbursement view Coming Soon"}, status=status.HTTP_200_OK
        )

    # not implemented yet
    def post(self, request):
        return Response(
            {"message": "Airtel disbursement view Post- Coming Soon"}, status=status.HTTP_200_OK
        )
