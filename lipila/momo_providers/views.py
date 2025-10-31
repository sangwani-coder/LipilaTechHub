
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from rest_framework import status
import json
from django.http import JsonResponse
from lipila.momo_providers.services.mtn import MtnMomo
from commanddesk.decorators import custom_login_required
from lipila.utils import update_transaction_status
from lipila.models import Collection, Disbursement

# Globals
User = get_user_model()
MTN_CLIENT = MtnMomo()

# Airtel API integration views
@custom_login_required
def airtel_collection_view(request):
    """
        This view handles getting payment information from user
        submitted forms and queries the airtel API for collection of payments
        from airtel money users.
    """
    # Implement logic here
    pass


# Airtel API integration views
@custom_login_required
def airtel_disbursement_view(request):
    """
        This view handles getting payment information from user
        submitted forms and queries the airtel API for disbursement of funds
        to airtel money users. Saves transactions in database.
    """
    # Implement logic here
    pass

# MTN API integration views
@custom_login_required
def mtn_collection_view(request):
    """
        This view handles getting payment information from user
        submitted forms and queries the airtel API for collection of payments
        from mtn money users. Saves transactions in database.
    """
    # Implement logic here
    pass

@custom_login_required
def mtn_disbursement_view(request):
    """
        This view handles getting payment information from user
        submitted forms and queries the airtel API for disbursement of funds
        to airtel money users. Saves transactions in database.
    """
    # Implement logic here
    pass

@csrf_exempt
def mtn_check_payment_status(request, reference_id, transaction_type):
    """
    Endpoint to manually check the status of an MTN payment transaction.
    Args:
        request (Django HttRequest): The incoming HTTP request.
        reference_id (str): The user reference ID associated with the transaction.
        transaction_type (str): Type of transaction - 'disbursement' or 'payment'.
    Returns:
        JsonResponse: A JSON response containing the transaction status or error message.
    """
    if request.method == "GET":
        if transaction_type == "disbursement":
            try:
                transaction_id = Disbursement.objects.get(user_reference_id=reference_id).transaction_id
            except Disbursement.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Item not found.'}, status=404)
            response = MTN_CLIENT.get_transaction_status(transaction_id, 'transfer')
        elif transaction_type == "payment":
            try:
                transaction_id = Collection.objects.get(user_reference_id=reference_id).transaction_id
            except Collection.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Item not found.'}, status=404)
            response = MTN_CLIENT.get_payment_status(transaction_id)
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
def api_callback_view(request):
    """
    Callback view to handle asynchronous updates from 3rd Party APIS
    Args:
        request (Django HttRequest): The incoming HTTP request.
    Returns:
        JsonResponse: A JSON response containing the transaction status or error message.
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
