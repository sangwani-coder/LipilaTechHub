from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from lipila.models import Businesse
from api.utils import generate_reference
import requests
from django.conf import settings
from django.contrib.auth.models import User

from CommandDesk.models import Transaction

MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL


@csrf_exempt
def submit_bill_collection(request):
    if request.method == "POST":
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        store_code = request.POST.get("store")
        description = request.POST.get("description")
        user_reference_id = generate_reference()

        try:
            owner = User.objects.get(pk=store_code)
            
        except User.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Payee not found'}, status=404)

        # Process the payment here (e.g., call the payment API)
        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == 'mtn' else AIRTEL_API_URL

        transaction = Transaction.objects.create(
            owner=owner,
            amount=amount,
            description=description,
            reference=user_reference_id,
            wallet_type=provider,
            payer_msisdn=mobile_number,
        )

        # Make the POST request to the API endpoint
        response = requests.post(api_url + '?transaction=payment', json={
            "payer": mobile_number,
            "amount": amount,
            "reference": description,
            "wallet_type": provider.upper(),
            "user_reference_id": user_reference_id,
            "api_user": owner.pk,
        })

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = 'PROCESSING'
            transaction.save()
            return JsonResponse({'status': 'success', 'message': 'Payment submitted successfully'})
        else:
            transaction.status = 'FAILED'
            transaction.save()
            return JsonResponse({'status': 'failed', 'message': 'Payment failed. Please try again later'}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=400)