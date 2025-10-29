from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.conf import settings
from django.contrib import messages
from django.utils import timezone

# Update the views to match new logic
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from rest_framework import status
import json

cache = settings.REDIS_CLIENT
from commanddesk.decorators import custom_login_required
from .utils import get_business_profile, update_transaction_status
User = get_user_model()
now = timezone.localtime(timezone.now())

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK
from .forms import CollectionForm


# ---- Collection POS ----
def collection_pos(request):
    if request.method == "POST":
        form = CollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.business = get_business_profile(request.user)
            collection.save()
            messages.success(request, "Payment request created successfully!")
            return redirect("lipila:collection_pos")
    else:
        form = CollectionForm()
        
    return render(request, "lipila/collection_pos.html", {"form": form,})


@custom_login_required
def dashboard_view(request):
        
    context = {
    }
    
    return render(request, "lipila/dashboard.html", context)


@csrf_exempt
def api_callback_view(request):
    """
    Callback view to handle asynchronous updates from 3rd Party APIS
    """
    if request.method == "POST":
        try:
            # Parse the MTN API JSON payload
            data = json.loads(request.body)
            transaction_id = data.get("financialCollectionId")
            status_update = data.get("status")

            # Implement for Airtel, Zamtel, Pawapay

            # Update the transaction status
            response_data, response_status = update_transaction_status(transaction_id, status_update)
            return JsonResponse(response_data, status=response_status)

        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON payload."}, status=status.HTTP_400_BAD_REQUEST)
    
    # If request method is not POST, return Method Not Allowed
    return JsonResponse({'status': 'OK', "message": "Endpoint ready"}, status=status.HTTP_200_OK)
