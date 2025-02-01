from django.contrib.auth.decorators import login_required
from django.utils.timezone import now
from django.shortcuts import render
from django.urls import reverse
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from django.shortcuts import redirect
from django.contrib.auth.models import User
from django.db.models import Q
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# Custom modules
from api.utils import generate_reference
from CommandDesk.models import Transaction
from CommandDesk.utils import (
    create_transaction,
    update_transaction_status,
    request_withdrawal,
    process_withdrawal,
    )
from lipila.models import Businesse, Product, PosTransaction, Discount
from lipila.utils import generate_pdf_receipt, get_user_business, save_pos_transaction

# Get the API URLs from the settings
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


@login_required
def disbursement_transactions(request):
    transactions = Transaction.objects.all(transaction_type="disbursement")
    return render(request, "lipila/admin/disbursement_transactions.html", {"transactions": transactions})


@login_required
def approve_withdrawal(request, pk):

    if request.method == "POST":
        withdraw = Transaction.objects.get(pk=pk)
        amount = withdraw.amount
        account_number = withdraw.account_number
        reference = withdraw.reference
        wallet_type = withdraw.wallet_type.lower()
        description = f"Payment to {account_number}" 
       
        is_valid, message = process_withdrawal(withdraw)
        if not is_valid:
            messages.info(request, message)
            return redirect("lipila:mtn_disbursement")
        
        transaction = create_transaction(
            withdraw.owner,
            User,
            amount,
            account_number,
            reference,
            payer=request.user,
            description="Pay out",
            transaction_type="disbursement",
        )
        
        api_url = MTN_API_URL if wallet_type == "mtn" else AIRTEL_API_URL

        # Make the POST request to the API endpoint
        response = requests.post(
            api_url + "?transaction=disbursement",
            json={
                "payee": account_number,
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
            transaction.save()
            messages.success(request, f"Payment to  {account_number} Sent Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/"
            )

            status_update = payment_status_response.json().get("message")
            update_transaction_status(transaction.reference, status_update)
            return redirect("lipila:mtn_disbursement")
        else:
            messages.error(request, "Payment failed! Try again later.")
            transaction.status = "failed"
            transaction.save()
            return redirect("lipila:mtn_disbursement")
    messages.error(request, "Method not allowed")
    return render(request, "failed.html")


@login_required
def reject_withdrawal(request, pk):
    if request.method == "POST":
        withdraw = Transaction.objects.get(pk=pk)
        withdraw.status = "failed"
        reason = request.POST.get("reason")
        messages.success(request, f"Success")
        return render(request, "success.html")


@login_required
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

    if request.method == "GET":
        pending_payouts = Transaction.objects.filter(status="pending", transaction_type='collection')
        return render(
            request,
            "lipila/admin/disbursement.html",
            {"withdrawal_requests": pending_payouts},
        )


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
