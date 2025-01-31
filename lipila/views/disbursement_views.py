from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils.timezone import now
from django.shortcuts import render
from django.urls import reverse
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from django.shortcuts import redirect
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# Custom modules
from api.utils import generate_reference
from CommandDesk.models import Withdrawal, Disbursement
from CommandDesk.utils import create_transaction, update_transaction_status
from lipila.models import Businesse, Product, PosTransaction, Discount
from lipila.utils import generate_pdf_receipt, get_user_business, save_pos_transaction

# Get the API URLs from the settings
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


@login_required
def disbursement_transactions(request):
    transactions = Disbursement.objects.all()
    return render(request, "lipila/admin/disbursement_transactions.html", {"transactions": transactions})

@login_required
def disbursement_view(request):
    withdrawal_requests = Withdrawal.objects.filter(status="pending")
    return render(
        request,
        "lipila/admin/disbursement.html",
        {"withdrawal_requests": withdrawal_requests},
    )


@login_required
def approve_withdrawal(request, pk):

    if request.method == "POST":
        withdraw = Withdrawal.objects.get(pk=pk)
        amount = withdraw.amount
        account_number = withdraw.account_number
        reference = withdraw.reference
        wallet_type = withdraw.wallet_type.lower()
        description = f"Payment to {account_number}" 
       
        transaction = create_transaction(
            request,
            request.user,
            withdraw,     
            amount,
            account_number,
            reference,
            description,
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
            return redirect("lipila:disbursement")
        else:
            messages.error(request, "Payment failed! Try again later.")
            transaction.status = "failed"
            transaction.save()
            return redirect("lipila:disbursement")
    messages.error(request, "Method not allowed")
    return render(request, "failed.html")


@login_required
def reject_withdrawal(request, pk):
    if request.method == "POST":
        obj = Withdrawal.objects.get(pk=pk)
        reason = request.POST.get("reason")
        messages.success(request, f"{obj} Rejected: {reason}")
        return render(request, "success.html")


@login_required
def mtn_disbursement_view(request):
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
            payee = Businesse.objects.get(phone=mobile_number).owner
        except Businesse.DoesNotExist:
            messages.error(request, "Payee not found.")
            return render(request, "failed.html")

        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == "mtn" else AIRTEL_API_URL

        payer = request.user
        transaction = create_transaction(
            request,
            payer,
            payee,
            amount,
            mobile_number,
            user_reference_id,
            description,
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
            messages.success(request, f"Payment to  {payee} Sent Successfully.")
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
        withdrawal_requests = Withdrawal.objects.filter(status="pending")
        return render(
            request,
            "lipila/admin/disbursement.html",
            {"withdrawal_requests": withdrawal_requests},
        )


class AirtelDisbursementView(APIView):
    def get(self, request):
        return Response(
            {"message": "Airtel disbursement view"}, status=status.HTTP_200_OK
        )

    # not implemented yet
    def post(self, request):
        return Response(
            {"message": "Airtel disbursement view"}, status=status.HTTP_200_OK
        )
