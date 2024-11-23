from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
import requests
from api.utils import generate_transaction_id
from django.conf import settings
from django.contrib.auth.models import User

# Define your API endpoints
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL


@require_http_methods(["GET", "POST"])
def checkout(request):
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        client = request.POST.get("client")
        description = request.POST.get("description")
        transaction_id = generate_transaction_id()
        client = request.POST.get('api_user')
        try:
            api_user =  User.objects.get(username=client)
        except User.DoesNotExist:
            pass

        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == 'mtn' else AIRTEL_API_URL

        # Make the POST request to the API endpoint
        response = requests.post(api_url, json={
            "payer": mobile_number,
            "amount": amount,
            "reference": description,
            "wallet_type": provider.upper(),
            "transaction_id": transaction_id,
            "api_user": api_user.pk,
        })

        # Check if the API response was successful
        if response.status_code == 201:
            return JsonResponse({'status': 'success', 'message': 'Payment request sent successfully'})
        else:
            return JsonResponse({'status': 'error', 'message': 'Failed to send payment request'}, status=response.status_code)

    # Get amount and description from GET parameters for rendering
    amount = request.GET.get("amount")
    description = request.GET.get("description")
    provider = request.GET.get("provider")
    api_user = request.GET.get('client_id', '')

    try:
        client =  User.objects.get(pk=int(api_user))
    except (User.DoesNotExist, TypeError, ValueError):
        client = 'no client found'

    return render(request, "checkout.html", {
        "amount": amount,
        "description": description,
        "provider": provider,
        "client":client
    })


def embedded_form(request):
    # Retrieve client_id from the query parameters
    client_id = request.GET.get('client_id', '')

    # Pass it to the template context
    return render(request, 'embedded_form.html', {'client': client_id})


def submit_form(request):
    if request.method == 'POST':
        # Retrieve the client_id
        client_id = request.POST.get('api_user')

        # Process the client_id as needed
        return JsonResponse({'status': 'success', 'client_id': client_id})
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)
