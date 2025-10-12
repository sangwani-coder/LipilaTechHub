from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from django.conf import settings
from django.db import models
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse

# Update the views to match new logic
from django.contrib.auth import logout
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from rest_framework import status
import requests
import json
from api.momo import MtnMomo

cache = settings.REDIS_CLIENT

from api.utils import generate_reference
from commanddesk.decorators import custom_login_required
from commanddesk.models import Business
from .utils import get_business_profile
User = get_user_model()
now = timezone.localtime(timezone.now())

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK
from .models import Collection, Disbursement
from .forms import CollectionForm


# ---- Collection POS ----
def collection_pos(request):
    if request.user.user_type =='admin':
        cashier = get_object_or_404(User, pk=request.user.pk)
    else:
        messages.info(request, 'Permission Denied! Contact administrator.')
        return render(request, 'failed.html')
    from django.utils.dateparse import parse_datetime

    shift_start = request.session.get("shift_start")
    if shift_start:
        shift_start = parse_datetime(shift_start)

    if request.method == "POST":
        form = CollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.business = get_business_profile(request.user)
            collection.transaction_id = f"TXN{cashier.pk}{Collection.objects.count()+1}"  # Simple txn id
            collection.save()
            messages.success(request, "Payment request created successfully!")
            return redirect("lipila:collection_pos")
    else:
        form = CollectionForm()
        
    collections = cashier.collections.order_by("-created_on")
    return render(request, "lipila/collection_pos.html", {
        "form": form,
        "collections": collections,
        "cashier": cashier,
        "shift_start": shift_start,
        })
  
# @custom_login_required
def dashboard_view(request):
    # Calculate total collections for today
    today = timezone.localtime(timezone.now()).date()
    cashier_profile = get_business_profile(request.user)
    
    user_collections = Collection.objects.filter(
        created_on__date=today,
        status='successful',
        user=cashier_profile,
        object_id=request.user.id,
    )
    total_collections = user_collections.count()
    # Aggregate total amount collected today
    total_amount = user_collections.aggregate(total_amount=models.Sum('amount'))['total_amount'] or 0
    # Aggregate total amount collected all time
    all_collections = Collection.objects.filter(
        user=cashier_profile,
        status='successful')
    total_amount_all_time = all_collections.aggregate(
            total_amount=models.Sum('amount'))['total_amount'] or 0
    collections = all_collections.order_by("-created_on")[:5]
    context = {
        "total_collections": total_collections,
        "total_amount": total_amount,
        "total_amount_all_time": total_amount_all_time,
        "collections": collections,
    }
    
    return render(request, "lipila/dashboard.html", context)


'''
Fix the views to match new models
'''

def create_transaction():
    """
    Implement in utils. Update doc string afterwards.
    """
    pass

def update_transaction_status():
    """
    Implement in utils. Update doc string afterwards.
    """
    pass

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
            business = Business.objects.get(primary_phone=mobile_number).admin
        except Business.DoesNotExist:
            messages.error(request, "Payee not found.")
            return render(request, "failed.html")

        # Determine the endpoint to call
        api_url = settings.LIPILA_MTN_ENDPOINT if provider == "mtn" \
            else settings.LIPILA_AIRTEL_ENDPOINT

        transaction_id = generate_reference()
        transaction = create_transaction(
            business.admin,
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


mtn_client = MtnMomo()
@csrf_exempt
def check_payment_status(request, reference_id, transaction_type):
    """Endpoint to manually check the status of a payment transaction."""
    if request.method == "GET":
        if transaction_type == "disbursement":
            try:
                transaction_id = Disbursement.objects.get(user_reference_id=reference_id).transaction_id
            except Disbursement.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Item not found.'}, status=404)
            response = mtn_client.get_transaction_status(transaction_id, 'transfer')
        elif transaction_type == "payment":
            try:
                transaction_id = Collection.objects.get(user_reference_id=reference_id).transaction_id
            except Collection.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Item not found.'}, status=404)
            response = mtn_client.get_payment_status(transaction_id)
        else:
            return JsonResponse({'status': 'error', "message": "Invalid Parameter."}, status=status.HTTP_400_BAD_REQUEST)
        if response.status_code == 200:
            status_update = response.json().get("status")
            response_data, response_status = update_transaction_status(transaction_id, status_update)
            return JsonResponse(response_data, status=response_status)
        else:
            return JsonResponse({'status': response.data['reason']}, status=response.status_code)
    return JsonResponse({'status': 'error', "message": "Method not allowed."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)


@csrf_exempt
def mtn_callback(request):
    """Callback view to handle asynchronous updates from MTN MoMo API."""
    if request.method == "POST":
        try:
            # Parse the JSON payload
            data = json.loads(request.body)
            transaction_id = data.get("financialCollectionId")
            status_update = data.get("status")

            # Update the transaction status
            response_data, response_status = update_transaction_status(transaction_id, status_update)
            return JsonResponse(response_data, status=response_status)

        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON payload."}, status=status.HTTP_400_BAD_REQUEST)
    
    # If request method is not POST, return Method Not Allowed
    return JsonResponse({'status': 'OK', "message": "Endpoint ready"}, status=status.HTTP_200_OK)
