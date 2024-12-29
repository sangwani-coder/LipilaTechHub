from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from lipila.models import Businesse
from api.utils import generate_reference
import requests
from django.conf import settings
from django.contrib.auth.models import User

from CommandDesk.models import Transaction
from CommandDesk.utils import update_transaction_status

MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL


@csrf_exempt
def submit_bill_collection(request):
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        store_code = request.POST.get("store")
        description = request.POST.get("description")
        user_reference_id = generate_reference()

        if request.user.is_authenticated:
            owner = request.user
        else:
            try:
                owner = Businesse.objects.get(business_id=store_code).owner
            except Businesse.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Business not found'}, status=404)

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

            # Check the payment status
            payment_status_response = requests.get(f'check_payment_status/{transaction.reference}')
            if payment_status_response.status_code == 200:
                status_update = payment_status_response.json().get("status")
                response_data, response_status = update_transaction_status(transaction.reference, status_update)
                return JsonResponse(response_data, status=response_status)
            else:
                return JsonResponse(payment_status_response.json(), status=payment_status_response.status_code)
        else:
            transaction.status = 'FAILED'
            transaction.save()
            return JsonResponse({'status': 'failed', 'message': 'Payment failed. Please try again later'}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=400)