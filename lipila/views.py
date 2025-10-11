from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.conf import settings
from django.db import models
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse
from django.contrib.contenttypes.models import ContentType
from lipila.utils import get_business_profile
from api.utils import generate_reference
from commanddesk.decorators import custom_login_required
from commanddesk.models import Business
User = get_user_model()
now = timezone.localtime(timezone.now())

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import ZpayUser, Collection, Disbursement
from .forms import ZpayUserForm, ZpayUserLoginForm, CollectionForm


# ---- ZpayUser CRUD ----
def user_list(request):
    users = ZpayUser.objects.all()
    return render(request, "zpay/user_list.html", {"users": users})


def user_add(request):
    if request.method == "POST":
        form = ZpayUserForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "User added successfully!")
            return redirect("zpay:user_list")
    else:
        form = ZpayUserForm(business_profile=get_business_profile(request.user))
    return render(request, "zpay/user_form.html", {"form": form})


def user_edit(request, pk):
    user = get_object_or_404(ZpayUser, pk=pk)
    if request.method == "POST":
        form = ZpayUserForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "User updated successfully!")
            return redirect("zpay:user_list")
    else:
        form = ZpayUserForm(instance=user)
    return render(request, "zpay/user_form.html", {"form": form})


def user_delete(request, pk):
    user = get_object_or_404(ZpayUser, pk=pk)
    if request.method == "POST":
        user.delete()
        messages.success(request, "User deleted successfully!")
        return redirect("zpay:user_list")
    return render(request, "zpay/user_confirm_delete.html", {"user": user})


# ---- ZpayUser Login for Collection ----
def zpay_login(request):
    if request.method == "POST":
        form = ZpayUserLoginForm(request.POST)
        if form.is_valid():
            login_id = form.cleaned_data["login_id"]
            password = form.cleaned_data["password"]
            try:
                zpay_user = ZpayUser.objects.get(login_id=login_id, password=password)
                request.session["zpay_user_id"] = zpay_user.pk
                request.session["shift_start"] = timezone.now().isoformat()
                messages.success(request, f"Welcome {zpay_user.employee.get_full_name}!")
                return redirect("zpay:collection_pos")
            except ZpayUser.DoesNotExist:
                messages.error(request, "Invalid login ID or password")
    else:
        form = ZpayUserLoginForm()
    return render(request, "zpay/zpay_login.html", {"form": form})

def end_shift(request):
    request.session.pop("zpay_user_id", None)
    request.session.pop("shift_start", None)
    messages.info(request, "Shift ended. You have been logged out.")
    return redirect("zpay:zpay_login")

# ---- Collection POS ----
def collection_pos(request):
    if request.user.user_type =='admin':
        zpay_user = get_object_or_404(ZpayUser, pk=request.user.id)
    else:
        zpay_user_id = request.session.get("zpay_user_id")
        if not zpay_user_id:
            return redirect("zpay:zpay_login")

        zpay_user = get_object_or_404(ZpayUser, pk=zpay_user_id)
    from django.utils.dateparse import parse_datetime

    shift_start = request.session.get("shift_start")
    if shift_start:
        shift_start = parse_datetime(shift_start)

    if request.method == "POST":
        form = CollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.user = zpay_user
            collection.transaction_id = f"TXN{zpay_user.pk}{Collection.objects.count()+1}"  # Simple txn id
            collection.save()
            messages.success(request, "Payment request created successfully!")
            return redirect("zpay:collection_pos")
    else:
        form = CollectionForm()
        
    collections = zpay_user.collections.order_by("-created_on")
    return render(request, "zpay/collection_pos.html", {
        "form": form,
        "collections": collections,
        "zpay_user": zpay_user,
        "shift_start": shift_start,
        })
    
def user_collections(request):
    zpay_user_id = request.session.get("zpay_user_id")
    if not zpay_user_id:
        return redirect("zpay:zpay_login")

    zpay_user = get_object_or_404(ZpayUser, pk=zpay_user_id)
    collections = zpay_user.collections.order_by("-created_on")
    return render(request, "zpay/collections.html", {"collections": collections, "zpay_user": zpay_user})

@custom_login_required
def dashboard_view(request):
    # Calculate total collections for today
    today = timezone.localtime(timezone.now()).date()
    zpay_profile = ContentType.objects.get_for_model(request.user)
    
    user_collections = Collection.objects.filter(
        created_on__date=today,
        status='successful',
        user=zpay_profile,
        object_id=request.user.id,
    )
    total_collections = user_collections.count()
    # Aggregate total amount collected today
    total_amount = user_collections.aggregate(total_amount=models.Sum('amount'))['total_amount'] or 0
    # Aggregate total amount collected all time
    all_collections = Collection.objects.filter(
        user=zpay_profile,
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
    
    return render(request, "lipila/admin/dashboard.html", context)


def terms_view(request):
    return render(request, "lipila/info/terms.html")


def privacy_policy_view(request):
    return render(request, "lipila/info/privacy.html")

def cookie_policy_view(request):
    return render(request, "lipila/info/cookies.html")


'''
Fix the views to match new models
'''

def create_transaction():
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
            business = Business.objects.get(phone=mobile_number).owner
        except Business.DoesNotExist:
            messages.error(request, "Payee not found.")
            return render(request, "failed.html")

        # Determine the endpoint to call
        api_url = settings.LIPILA_MTN_ENDPOINT if provider == "mtn" \
            else settings.LIPILA_AIRTEL_ENDPOINT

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

        success_url = reverse("zpay:success")
        fail_url = reverse("zpay:fail")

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


# Update the views to match new logic
from django.contrib.auth import logout
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from rest_framework import views, viewsets, status
from rest_framework.response import Response
import requests
import json
from api.momo import MtnMomo, AirtelMomo

cache = settings.REDIS_CLIENT

from .utils import update_transaction_status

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
