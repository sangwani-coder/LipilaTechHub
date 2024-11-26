from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
import requests
from api.utils import generate_transaction_id, generate_reference
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.urls import reverse
# Define your API endpoints
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL


# @login_required
def standalone_form(request):
    try:
        api_user = User.objects.get(username='pita')
    except User.DoesNotExist:
        pass

    return render(request, "payment_form.html", {
        "client": api_user,
    })


def embedded_form(request):
    # Get amount and description from GET parameters for rendering
    amount = request.GET.get("amount")
    description = request.GET.get("description")
    provider = request.GET.get("provider")
    api_user = request.GET.get('client_id', '')
    user_reference_id = generate_reference()

    try:
        client = User.objects.get(pk=int(api_user))
    except (User.DoesNotExist, TypeError, ValueError):
        client = 'no client found'

    return render(request, "embedded_form.html", {
        "amount": amount,
        "description": description,
        "provider": provider,
        "client": client,
        "user_reference_id": user_reference_id,
    })


def submit_payment_form(request):
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        client = request.POST.get("client")
        description = request.POST.get("description")
        user_reference_id = generate_reference()
        client = request.POST.get('api_user')
        try:
            api_user = User.objects.get(username=client)
        except (User.DoesNotExist, UnboundLocalError):
            return JsonResponse({'status': 'error', 'message': 'An unknown error occured, Please try again later'}, status=500)

        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == 'mtn' else AIRTEL_API_URL

        # Make the POST request to the API endpoint
        response = requests.post(api_url, json={
            "payer": mobile_number,
            "amount": amount,
            "reference": description,
            "wallet_type": provider.upper(),
            "user_reference_id": user_reference_id,
            "api_user": api_user.pk,
        })

        # Check if the API response was successful
        if response.status_code == 201:
            return render(request, 'success.html')
        else:
            return render(request, 'failed.html')


def success(request):
    return render(request, 'success.html')


def failure(request):
    return render(request, 'failed.html')
