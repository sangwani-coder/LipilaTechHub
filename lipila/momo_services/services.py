"""Defines classes and methods that interact with the airtel momo api"""
import json
from django.conf import settings
from rest_framework.response import Response
from .utils import make_request
from .utils import basic_auth, is_payment_details_valid, is_deposit_details_valid
from .utils import generate_transaction_id

redis_client = settings.REDIS_CLIENT

class AirtelMomo:
    """
    Handles Airtel Money Collections and Disbursement API interactions.
    """

    BASE_URL = 'https://openapiuat.airtel.africa'

    def authorization(self, client_id: str, client_secret: str) -> json:
        """
        This function is used to get OAUTH2 access_token from the api
        that will be used as bearer token for the API that we will be going calling.

        Args:
            client_id(str): string formated uuid4 number unique for all clients.
            client_secret(str): str formatted uuid4 found in airtel dashboard.

        Returns: Json object with  {access_token: "", expires_in:"", "token_type":"bearer"}
        """
        headers = {
            'Content-Type': 'application/json',
            'Accept': '*/*',
        }
        print('Defining data')
        data = {
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "client_credentials"
        }
        # Production -- https://openapi.airtel.africa/
        url = f'{self.BASE_URL}/auth/oauth2/token/'
        response = make_request('POST', url, headers=headers, payload=data)

        return response


    def disburse(self, pin: str, reference: str, payee={}, transaction={}) -> json:
        """
        This function is used to send money to a user.

        Args:
            pin(str): Encrypted four digit numeric pin to be sent in
                    a transaction request to complete the payment
            reference(str): Reference for service / goods purchased.
            payee['wallet'](str): Type of wallet where the payee wants the money to be credited.
            payee['msisdn'](str): the mobile number of the payee to pay to.
            transaction[id](str): unique random transaction id
            transaction[amount](int): the amount to collect from a consumer.
            transaction[country](str): the country of the consumer(optional)
            transaction[currency](str): the currency of the consumer(optional).

        Returns: json object.
        """

        headers = {
            'Content-Type': 'application/json',
            'Accept': '*/*',
            'X-Country': 'ZM',
            'X-Currency': 'ZMW',
            'Authorization': 'Bearer UCcp1oe*******xCzki2w',
            'x-signature': 'MGsp*********Ag==',
            'x-key': 'DVZC*******************NM='
        }
        data = {
            "payee": {
                "msisdn": "75****26",
                "wallet_type": "SALARY or NORMAL"
            },
            "reference": "AB***141",
            "pin": "KYJ************Rsa44",
            "transaction": {
                "amount": 1000,
                "id": "AB***141",
                "type": "B2C or B2B"
            }
        }
        url = f'{self.BASE_URL}/standard/v3/disbursements/'
        response = make_request('POST', url, headers=headers, payload=data)

        return response


    def request_payment(self, access_token: str, reference: str, subscriber={}, transaction={}) -> json:
        """
        This function is used to request a payment from a consumer.

        Args:
            access_token(str): OAUTH2 str from airtel used to access api
            reference(str): Reference for service / goods purchased.
            subscriber['country'](str): the country of the subscriber.
            subscriber['currency'](str): the currency of the subscriber(optional).
            subscriber['msisdn'](str): the mobile number of the subscriber to collect from.
            transaction[id](str): unique random transaction id
            transaction[amount](int): the amount to collect from a consumer.
            transaction[country](str): the country of the consumer(optional)
            transaction[currency](str): the currency of the consumer(optional).

        Returns: json object.
        """

        headers = {
            'Accept': '*/* ',
            'Content-Type': 'application/json',
            'X-Country': '',
            'X-Currency': '',
            'Authorization': f'Bearer {access_token}',
            ' x-signature': '',
            ' x-key': ''
        }

        data = {
            "reference": reference,
            "subscriber": {
                "country": subscriber['country'],
                "currency": subscriber['currency'],
                "msisdn": subscriber['msisdn']
            },
            "transaction": {
                "amount": transaction['amount'],
                "country": transaction['country'],
                "currency": transaction['currency'],
                "id": id
            }
        }
        url = f'{self.BASE_URL}/merchant/v2/payments/'
        response = make_request('POST', url, headers=headers, payload=data)

        return response

    def get_transaction_status(self, id: str, transType:str, version:int) -> json:
        """
        This function is used to enquire for the transaction status
        matching id.

        Args:
            id(str): The transaction id of a COMPLETED transaction.
            transType(str): the type of transaction. options are (payments or disbursements)
            version(int): the version of the api (payments=v1 disbursements=v3)

        Returns: str
        """
        headers = {
            'Accept': '*/* ',
            'X-Country': 'UG',
            'X-Currency': 'UGX',
            'Authorization': 'Bearer UC*******2w'
        }
        
        url = f'{self.BASE_URL}/standard/v{version}/{transType}/{id}/'
        response = make_request('GET', url, headers=headers)

        return response


    def call_back(self, call_back_path):
        """
        This functions checks the status of the transaction.
        Args:
            call_back_path(str): Should be set in airtel dashboard application settings.

        Returns: json object
        """
        headers = {
            'Content-Type': 'application/json'
        }
        
        url = f'{self.BASE_URL}/{call_back_path}/'
        response = make_request('POST', url, headers=headers)
        return response

    def get_balance(self,):
        headers = {
            'Accept': '*/*',
            'X-Country': 'UG',
            'X-Currency': 'UGX',
            'Authorization': 'Bearer UC*****2w'
        }
        url = f'{self.BASE_URL}/standard/v1/users/balance/'
        response = make_request('GET', url, headers=headers)
        
        return response


class MTNBase:
    """Base class for interacting with the MTN MoMo API."""

    BASE_URL = settings.MTN_BASE_URL

    def __init__(self):
        self.x_target_environment = settings.MTN_TARGET_ENV
        self.content_type = 'application/json'
        self.subscription_key = ''
        redis_client.set('x_reference_id', generate_transaction_id())
        
    def create_api_user(self) -> Response:
        """
        Creates an API user in the sandbox environment.
        """
        url = f"{self.BASE_URL}/v1_0/apiuser"
        headers = {
            'X-Reference-Id': settings.MTN_API_USER,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Content-Type': self.content_type
        }
        payload = {"providerCallbackHost": settings.CALLBACK_HOST}
        return make_request('POST', url, headers, payload)

    def create_api_key(self, endpoint) -> Response:
        """Creates an API key for an API user in the sandbox environment.
        And sets the value for the api_key variable.
        """
        url = f"{self.BASE_URL}/v1_0/apiuser/{settings.MTN_API_USER}/apikey"
        headers = {'Ocp-Apim-Subscription-Key': self.subscription_key}
        response = make_request('POST', url, headers)
        if response.status_code == 201:
            api_key = response.json().get('apiKey', '')
            redis_client.set(f'api_key_{endpoint}', api_key)
        return response

    def provision_sandbox(self, endpoint) -> Response:
        """Creates the API user and API key in the sandbox environment.
        calls the create_api_user() and create_api_key() functions.
        """
        api_user_response = self.create_api_user()
        if api_user_response.status_code == 201:
            return self.create_api_key(endpoint)
        return api_user_response

    
    def get_access_token(self, endpoint: str) -> str:
        """
        Retrieve a valid API token from redis_client or generate a new one.
        live and sandbox environments.

        Args:
            endpoint(str): options[collection, disbursement]

        Returns:
            api_token
        """
        cache_key = f"mtn_access_token_{endpoint}" 
        api_token = redis_client.get(cache_key)

        if not api_token:
            # If no token is found or expired, create a new one
            response = self.create_api_token(endpoint)
            if response.status_code == 200:
                api_token = 'Bearer ' + response.json().get('access_token', '')
                expires_in = response.json().get('expires_in', 3600)
                redis_client.set(cache_key, api_token, ex=expires_in)
            else:
                raise Exception(f"Failed to generate API token: {response.json()}")

        return api_token

    def create_api_token(self, endpoint: str) -> Response:
        """
        Generate a new access token for the MTN API in both sandbox and live environments.
        """
        url = f"{self.BASE_URL}/{endpoint}/token/"
        # Get api_key based on Debug mode
        if settings.DEBUG == True:
            api_key = redis_client.get(f'api_key_{endpoint}')
        else:
            api_key = settings.MTN_API_KEY
        
        headers = {
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': basic_auth(settings.MTN_API_USER, api_key),
        }
        return make_request('POST', url, headers)

    
    def validate_account_holder(self, subscription_key: str, account_holder_id_type: str, account_holder_id: str, endpoint: str) -> Response:
        """Validates if a user account is registered with MTN MoMo."""
        url = f"{self.BASE_URL}/{endpoint}/v1_0/accountholder/{account_holder_id_type}/{account_holder_id}/active"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Authorization': self.get_access_token(endpoint),
            'Ocp-Apim-Subscription-Key': subscription_key,
        }
        return make_request('GET', url, headers)


class MtnMomo(MTNBase):
    """Handles Mtn Momo Collections and Disbursement API interactions.
    """
    # COllections
    def request_to_pay(self, transaction_id:str, amount: str, payer: str) -> Response:
        """Requests payment from a MoMo user.

        Args:
            transaction_id(str): unique uuid4 str
            amount(str): the amount to collect from user
            payer(str): MSISDN payer mtn momo enabled number

        Returns:
            HTTP Response
        """
        if not is_payment_details_valid(amount, payer, transaction_id):
            return Response(status=400, data={'reason': 'Invalid payment details'})

        url = f"{self.BASE_URL}/collection/v1_0/requesttopay"
        payload = {
            "amount": amount,
            "currency": 'EUR',
            "externalId": 'LBS',
            "payer": {"partyIdType": "MSISDN", "partyId": payer},
            "payerMessage": "Pay for services",
            "payeeNote": f"Collect Payment from {payer}"
        }
        headers = {
            'X-Reference-Id': transaction_id,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'X-Target-Environment': self.x_target_environment,
            'Authorization': self.get_access_token('collection'),
            'Content-Type': self.content_type
        }
        return make_request('POST', url, headers, payload)


    def get_payment_status(self, transaction_id: str) -> Response:
        """Checks the status of a payment transaction.

        Args:
            transaction_id (str): The id used to request payment

        Returns:
            HTTP Response
        """
        url = f"{self.BASE_URL}/collection/v1_0/requesttopay/{transaction_id}"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': self.get_access_token('collection')
        }
        return make_request('GET', url, headers)


    def get_transaction_status(self, transaction_id:str, transaction: str) -> Response:
        """Gets the status of a disbursement transaction.
            Args:
                transaction_id(str): unique uuid4 str
                transaction(str): transfer or deposit
        """
        url = f"{self.BASE_URL}/disbursement/v1_0/{transaction}/{transaction_id}"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': self.get_access_token('disbursement'),
        }
        return make_request('GET', url, headers)

    # Disbursement methods
    def transfer(self, transaction_id:str, amount: str, payee: str) -> Response:
        """Sends money to a MoMo user.
        Args:
            transaction_id(str): unique uuid4 str
            amount(str): the amount to transfer to a payee
            payee(str): MSISDN payee mtn momo enabled number

        Returns:
            HTTP Response
        """
        if not is_deposit_details_valid(amount, payee, transaction_id):
            return Response(status=400, data={'reason': 'Invalid transfer details'})

        url = f"{self.BASE_URL}/disbursement/v1_0/transfer"
        payload = {
            "amount": amount,
            "currency": 'EUR',
            "externalId": 'LBS',
            "payee": {"partyIdType": "MSISDN", "partyId": payee},
            "payerMessage": f"Send money to {payee}",
            "payeeNote": "Lipila PayOut"
        }
        headers = {
            'X-Reference-Id': transaction_id,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'X-Target-Environment': self.x_target_environment,
            'Authorization': self.get_access_token('disbursement'),
            'Content-Type': self.content_type
        }
        return make_request('POST', url, headers, payload)

    def get_account_balance(self) -> Response:
        """Retrieves the account balance from MTN MoMo."""
        url = f"{self.BASE_URL}/disbursement/v1_0/account/balance"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': self.get_access_token('disbursement'),
        }
        return make_request('GET', url, headers)
    

def initialize_mtn_sandbox_and_tokens():
    """Provision sandbox and initialize API tokens for MTN."""
    print(f"Initializing MTN sandbox and token.")
    api_key1 = redis_client.get("api_key_collection")
    # api_key2 = redis_client.get("api_key_disbursement")
    cache_key_col = redis_client.get("mtn_access_token_collection")
    # cache_key_dis = redis_client.get("mtn_access_token_disbursement")

    endpoints = [
        ("collection", settings.MTN_COLLECTIONS_KEY),
        ("disbursement", settings.MTN_DISBURSEMENT_KEY),
    ]

    # Check if tokens are missing or expired
    if api_key1 is None or cache_key_col is None:
        for endpoint, subscription_key in endpoints:
            try:
                mtn_momo = MtnMomo()
                mtn_momo.subscription_key = subscription_key
                mtn_momo.provision_sandbox(endpoint)
                mtn_momo.get_access_token(endpoint)
                print(
                    f"Successfully initialized MTN {endpoint} sandbox and token.")
            except Exception as e:
                print(f"Failed to initialize MTN {endpoint} sandbox and token: {str(e)}")
        return "Successfully initialized mtn sandbox"
    else:
        return "Tokens still valid"