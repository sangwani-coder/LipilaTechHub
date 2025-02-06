import redis
from django.conf import settings
from rest_framework.response import Response
from .utils import make_request

# Configure the Redis client
redis_client = redis.StrictRedis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    password=settings.REDIS_PASSWORD,
    db=0
)

class MtnMomoService:
    BASE_URL = "https://sandbox.momodeveloper.mtn.com"  # Update with the correct base URL
    x_target_environment = "sandbox"  # Update with the correct target environment
    col_subscription_key = settings.MTN_COLLECTIONS_KEY
    dis_subscription_key = settings.MTN_DISBURSEMENT_KEY

    @staticmethod
    def get_payment_status(transaction_id: str) -> Response:
        """Checks the status of a payment transaction.

        Args:
            transaction_id (str): The id used to request payment

        Returns:
            HTTP Response
        """
        url = f"{MtnMomoService.BASE_URL}/collection/v1_0/requesttopay/{transaction_id}"
        headers = {
            'X-Target-Environment': MtnMomoService.x_target_environment,
            'Ocp-Apim-Subscription-Key': MtnMomoService.col_subscription_key,
            'Authorization': redis_client.get('mtn_api_token_collection')
        }
        return make_request('GET', url, headers)
    
   
    @staticmethod
    def get_transaction_status(transaction_id:str, transaction: str) -> Response:
        """Gets the status of a disbursement transaction.
            Args:
                transaction_id(str): unique uuid4 str
                transaction(str): transfer or deposit
        """
        url = f"{MtnMomoService.BASE_URL}/disbursement/v1_0/{transaction}/{transaction_id}"
        headers = {
            'X-Target-Environment': MtnMomoService.x_target_environment,
            'Ocp-Apim-Subscription-Key': MtnMomoService.dis_subscription_key,
            'Authorization': redis_client.get('mtn_api_token_disbursement'),
        }
        return make_request('GET', url, headers)
        