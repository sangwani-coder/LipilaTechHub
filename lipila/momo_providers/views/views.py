
from django.contrib.auth import get_user_model
from django.conf import settings
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse

# Update the views to match new logic
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from rest_framework import status
from lipila.momo_providers.services import MtnMomo

cache = settings.REDIS_CLIENT
from commanddesk.decorators import custom_login_required
from lipila.utils import update_transaction_status
User = get_user_model()
now = timezone.localtime(timezone.now())

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK
from lipila.models import Collection, Disbursement


@custom_login_required
def mtn_collection_view(request):
    """
    This view handles collection of payments from mtn subscribers
    """
    # Implement logic here
    pass

@custom_login_required
def mtn_disbursement_view(request):
    """
    This view handles the disbursement of funds to MTN mobile money wallets.
    """
    if request.method == "POST":
        # Get data from the form submission
        
        # Call MTN disbursement endpoint
        api_url = settings.LIPILA_MTN_ENDPOINT

        # Redirect user to next section
        success_url = reverse("lipila:success")
        fail_url = reverse("lipila:fail")

        # Check if the API response was successful
        status_code = '201'
        if status_code == 201:
            return JsonResponse(
                {"success": True, "success_url": success_url}, status=200            )
        else:
            messages.error(request, "Payment failed! Try again later.")
            return JsonResponse({"success": False, "fail_url": fail_url}, status=200)

mtn_client = MtnMomo()
@csrf_exempt
def mtn_check_payment_status(request, reference_id, transaction_type):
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
