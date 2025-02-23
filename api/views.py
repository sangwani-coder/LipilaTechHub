from django.contrib.auth import logout
from rest_framework import views, viewsets, status
from rest_framework.response import Response
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.permissions import AllowAny
from rest_framework.authtoken.models import Token
import requests
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json

# My modules
from .serializers import PaymentRequestSerializer, DisbursementRequestSerializer
from .models import PaymentRequest, DisbursementRequest
from .momo import MtnMomo, AirtelMomo
from .utils import generate_transaction_id
from .mtn_service import MtnMomoService

cache = settings.REDIS_CLIENT

from .utils import update_transaction_status

@csrf_exempt
def check_payment_status(request, reference_id, transaction_type):
    """Endpoint to manually check the status of a payment transaction."""
    if request.method == "GET":
        if transaction_type == "disbursement":
            try:
                transaction_id = DisbursementRequest.objects.get(user_reference_id=reference_id).transaction_id
            except DisbursementRequest.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Item not found.'}, status=404)
            response = MtnMomoService.get_transaction_status(transaction_id, 'transfer')
        elif transaction_type == "payment":
            try:
                transaction_id = PaymentRequest.objects.get(user_reference_id=reference_id).transaction_id
            except PaymentRequest.DoesNotExist:
                return JsonResponse({'status': 'error', 'message': 'Item not found.'}, status=404)
            response = MtnMomoService.get_payment_status(transaction_id)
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
    return JsonResponse({'status': 'error', "message": "Method not allowed."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)


class MtnTransactionViewSet(viewsets.ModelViewSet):
    """ViewSet for handling both Payment and Disbursement Requests via MTN MoMo API."""
    
    mtn_momo = MtnMomo()

    def get_queryset(self):
        """Return the appropriate queryset based on the transaction type."""
        transaction_type = self.request.query_params.get('transaction')
        if transaction_type == 'disbursement':
            return DisbursementRequest.objects.all()
        elif transaction_type == 'payment':
            return PaymentRequest.objects.all()
        
    def get_serializer_class(self):
        """Return the appropriate serializer based on the transaction type."""
        transaction_type = self.request.query_params.get('transaction')
        if transaction_type == 'disbursement':
            return DisbursementRequestSerializer
        return PaymentRequestSerializer

    def create(self, request, *args, **kwargs):
        """Handle the creation of a new payment or disbursement request."""
        transaction_type = request.query_params.get('transaction')
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Extract data from request
        amount = serializer.validated_data['amount']

        transaction_id = generate_transaction_id()
        serializer.save(transaction_id=transaction_id)

        # Determine whether to handle payment or disbursement
        if transaction_type == 'disbursement':
            payee = serializer.validated_data['payee']
            self.mtn_momo.subscription_key = settings.MTN_DISBURSEMENT_KEY
            response = self.mtn_momo.transfer(transaction_id, str(amount), payee)
        elif transaction_type == 'payment':
            payer = serializer.validated_data['payer']
            self.mtn_momo.subscription_key = settings.MTN_COLLECTIONS_KEY
            response = self.mtn_momo.request_to_pay(transaction_id, str(amount), payer)
        else:
            return Response({"message":"Unknown parameter"}, status=status.HTTP_400_BAD_REQUEST)

        # Check response from MTN API
        if response.status_code == 202:
            # Save transaction with pending status
            serializer.save(status="pending")
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        elif response.status_code in (401, 403, 500):
            return Response({'api': '3rd party error'}, status=response.status_code)
        else:
            serializer.save(status="failed")
            return Response(serializer.data, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    def list(self, request, *args, **kwargs):
        """Get the transaction status from MTN API using transaction_id."""
        transaction_type = request.query_params.get('transaction')
        transaction_id = request.query_params.get('transaction_id')

        if not transaction_id:
            return Response({"detail": "Collection ID is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Use get_queryset to dynamically fetch the correct model and then filter by transaction_id
        queryset = self.get_queryset()
        try:
            instance = queryset.get(transaction_id=transaction_id)
        except queryset.model.DoesNotExist:
            return Response({"detail": "Collection not found"}, status=status.HTTP_404_NOT_FOUND)
        

        # Determine whether to check payment or disbursement status
        if transaction_type == 'disbursement':
            response = MtnMomoService.get_transaction_status(transaction_id, 'transfer')
        elif transaction_type == 'payment':
            response = MtnMomoService.get_payment_status(transaction_id)
        else:
            return Response({"detail": "Invalid transaction type."}, status=status.HTTP_400_BAD_REQUEST)

        # Update and return transaction status if the API call is successful
        if response.status_code == 200:
            instance.status = response.json().get('status', 'UNKNOWN')
            instance.save()
            serializer = self.get_serializer(instance)
            return Response(serializer.data)

        return Response({"detail": response.data}, status=response.status_code)


class AirtelTransactionViewSet(viewsets.ModelViewSet):
    """ViewSet for handling both Payment and Disbursement Requests via Airtel MoMo API."""
    # Initialize Airtel MoMo API client
    airtel_momo = AirtelMomo()
    client_id = settings.AIRTEL_CLIENT_ID
    client_secret = settings.AIRTEL_CLIENT_SECRET_KEY
    access_token = airtel_momo.authorization(client_id, client_secret)

    def get_queryset(self):
        """Return the appropriate queryset based on the transaction type."""
        transaction_type = self.request.query_params.get('transaction')
        if transaction_type == 'disbursement':
            return DisbursementRequest.objects.all()
        elif transaction_type == 'payment':
            return PaymentRequest.objects.all()

    def get_serializer_class(self):
        """Return the appropriate serializer based on the transaction type."""
        transaction_type = self.request.query_params.get('transaction')
        if transaction_type == 'disbursement':
            return DisbursementRequestSerializer
        return PaymentRequestSerializer

    def create(self, request, *args, **kwargs):
        """Handle the creation of a new payment or disbursement request."""
        transaction_type = request.query_params.get('transaction')
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction_id = generate_transaction_id()
        serializer.save(transaction_id=transaction_id)

        amount = serializer.validated_data['amount']
        
        # Handle Payment Request
        if transaction_type == 'disbursement':
            payee = serializer.validated_data['payee']
            pin = ''  # Pin should be passed in the request or configured
            reference = ''  # Customize this as per the logic
            transaction = {}  # Adjust the transaction details
            try:
                response = self.airtel_momo.disburse(pin, reference, payee, transaction=transaction)
                if response.status_code == 202:
                    serializer.save(status="pending")
                    return Response(serializer.data, status=status.HTTP_201_CREATED)
                return Response({"detail": response.data}, status=response.status_code)
                
            except requests.RequestException as e:
                return Response({'error': f'Request to Airtel Momo API failed: {str(e)}'}, status=status.HTTP_502_BAD_GATEWAY)
            
        # Handle Disbursement Request
        elif transaction_type == 'payment':
            msisdn = serializer.validated_data['payer']
            reference = serializer.validated_data['reference']
            
            try:
                response = self.airtel_momo.request_payment(
                    access_token=self.access_token,
                    reference=reference,
                    subscriber={"msisdn": msisdn, "country": "ZM", "currency": "ZMW"},
                    transaction={"amount": amount, "currency": "ZMW", "country": "ZM", "id": transaction_id}
                )
                if response.status_code == 200:
                    response_json = response.json()
                    if response_json.get('status') == 'success':
                        serializer.save(status="pending")
                        return Response({'message': 'Payment request initiated successfully', 'transaction': serializer.data}, status=status.HTTP_201_CREATED)
                    return Response({'error': response_json.get('message', 'failed to initiate payment')}, status=status.HTTP_400_BAD_REQUEST)
                return Response({'error': 'failed to initiate payment: Invalid response from Airtel Momo'}, status=status.HTTP_502_BAD_GATEWAY)

            except requests.RequestException as e:
                return Response({'error': f'Request to Airtel Momo API failed: {str(e)}'}, status=status.HTTP_502_BAD_GATEWAY)
        else:
            return JsonResponse({"error": "Invalid Parameter."}, status=status.HTTP_400_BAD_REQUEST)

    def list(self, request, *args, **kwargs):
        """Get the transaction status from Airtel API using transaction_id."""
        transaction_type = request.query_params.get('transaction')
        transaction_id = request.query_params.get('transaction_id')
        
        if not transaction_id:
            return Response({"detail": "Collection ID is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Use get_queryset to dynamically fetch the correct model and then filter by transaction_id
        queryset = self.get_queryset()
        try:
            instance = queryset.get(transaction_id=transaction_id)
        except queryset.model.DoesNotExist:
            return Response({"detail": "Collection not found"}, status=status.HTTP_404_NOT_FOUND)
        

        # Determine whether to check payment or disbursement status
        if transaction_type == 'disbursement':
            response = self.airtel_momo.get_transaction_status(transaction_id, 'disbursements', 1)
        elif transaction_type == 'payment':
            response = self.airtel_momo.get_transaction_status(transaction_id, 'payments', 1)
        else:
            return Response({"detail": "Invalid transaction type."}, status=status.HTTP_400_BAD_REQUEST)

        # Update and return transaction status if the API call is successful
        if response.status_code == 200:
            instance.status = response.json().get('status', 'UNKNOWN')
            instance.save()
            serializer = self.get_serializer(instance)
            return Response(serializer.data)

        return Response({"detail": response.data}, status=response.status_code)
        

class TransactionHistoryView(views.APIView):
    """
    Retrieves all the Transactions for a user matching API key.
    """
    def get(self, request):

        transaction_id = request.query_params.get('api_key')

        if not api_key:
            return Response({"error": "api_key is missing"}, status=400)

        try:
            payment = PaymentRequest.objects.filter(api_key=api_key)
            serializer = PaymentRequestSerializer(payment)
            return Response(serializer.data, status=200)
        except PaymentRequest.DoesNotExist:
            return Response({"message": "No transactions found"}, status=404)
  

class APIRegularUserLoginView(ObtainAuthToken):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        try:
            serializer = self.serializer_class(data=request.data)
            serializer.is_valid(raise_exception=True)
            user = serializer.validated_data['user']
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'user': {
                    'username': user.username,
                    'user_id': user.pk
                }
            }, status=status.HTTP_200_OK)
        except Exception:
            return Response({"Error: Bad Request"}, status=400)


class APILogoutView(views.APIView):
    """" Logs out the current signed-in user"""

    def get(self, request, format=None):
        """GET request to flash user cookies and log them out"""
        logout(request)
        return Response(status=status.HTTP_200_OK)


class StatusCheckView(views.APIView):
    """
    Checks the status of the Lipila Momo API.
    """
    def get(self, request, *args, **kwargs):
        return Response({"status": "API is up and running"}, status=status.HTTP_200_OK)
