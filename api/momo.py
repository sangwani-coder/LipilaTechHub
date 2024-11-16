"""Defines classes and methods that interact witht he airtel momo api"""
from api.utils import make_request
import json
from django.conf import settings
from rest_framework.response import Response
from api.utils import basic_auth, is_payment_details_valid, is_deposit_details_valid


class AirtelMomo():
    """
    Handles Airtel Money Collections and Disbursemennt API interactions.
    """

    BASE_URL = 'https://openapiuat.airtel.africa'

    def authorization(self, client_id: str, client_secret: str) -> json:
        """
        This function is used to get OAUTH2 access_token from the api
        that will be used as bearer token for the API that we will be going calling.

        Args:
            client_id(str): string formated uuid4 number unique for all clients.
            client_secret(str): str formatted uuid4 found in airtels dashboard.

        Returns: Json object with  {access_token: "", expires_in:"", "token_type":"bearer"}
        """
        headers = {
            'Content-Type': 'application/json',
            'Accept': '*/*',
        }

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
        This function is ude to send money to a user.

        Args:
            pin(str): Encrypted four digit numeric pin to be send in 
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
            'X-Country': 'UG',
            'X-Currency': 'UGX',
            'Authorization': f'Bearer {access_token}',
            ' x-signature': 'MGsp*****************Ag==',
            ' x-key': 'DVZC*******************NM='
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
        This function is used to enqire for the transaction status
        matching id.

        Args:
            id(str): The transaction id of a COMPLETED transaction.
            transType(str): the type of transaction. options are (payments or disbursements)
            version(int): the version of the api (payments=v1 disbursements=v3)

        Returns: str
        """
        import requests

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

    BASE_URL = "https://sandbox.momodeveloper.mtn.com"

    def __init__(self, x_reference_id):
        self.x_target_environment = settings.MTN_TARGET_ENV
        self.content_type = 'application/json'
        self.api_key = ''
        self.api_token = ''
        self.subscription_key = ''
        self.x_reference_id = x_reference_id

    def create_api_user(self) -> Response:
        """Creates an API user in the MTN sandbox.
        """
        url = f"{self.BASE_URL}/v1_0/apiuser"
        headers = {
            'X-Reference-Id': self.x_reference_id,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Content-Type': self.content_type
        }
        payload = {"providerCallbackHost": settings.CALLBACK_URL_MTN}
        return make_request('POST', url, headers, payload)

    def create_api_key(self) -> Response:
        """Creates an API key for an API user in the sandbox environment.
        And sets the value for the api_key variable.
        """
        url = f"{self.BASE_URL}/v1_0/apiuser/{self.x_reference_id}/apikey"
        headers = {'Ocp-Apim-Subscription-Key': self.subscription_key}
        response = make_request('POST', url, headers)
        if response.status_code == 201:
            self.api_key = response.json().get('apiKey', '')
        return response

    def provision_sandbox(self) -> Response:
        """Creates the API user and API key in the sandbox environment.
        calls the create_api_user() and create_api_key() functions.
        """
        api_user_response = self.create_api_user()
        if api_user_response.status_code == 201:
            return self.create_api_key()
        return api_user_response

    def create_api_token(self, endpoint: str) -> Response:
        """Generates an access token for the MTN API.
        and sets the value for the api_token variable.

        Args:
            endpoint(str): collections or disbursement.
        """
        url = f"{self.BASE_URL}/{endpoint}/token/"
        headers = {
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': basic_auth(self.x_reference_id, self.api_key)
        }
        response = make_request('POST', url, headers)
        if response.status_code == 200:
            self.api_token = 'Bearer ' + response.json().get('access_token', '')
        return response

    def validate_account_holder(self, subscription_key: str, account_holder_id_type: str, account_holder_id: str, endpoint: str) -> Response:
        """Validates if a user account is registered with MTN MoMo."""
        url = f"{self.BASE_URL}/{endpoint}/v1_0/accountholder/{account_holder_id_type}/{account_holder_id}/active"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Authorization': self.api_token,
            'Ocp-Apim-Subscription-Key': subscription_key,
        }
        return make_request('GET', url, headers)


class MtnMomo(MTNBase):
    """Handles Mtn Momo Collections and Disbursemennt API interactions.

    Args:
        x_reference_id(str): unique uuid version4.
    """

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
            "externalId": 'lipilaPatron',
            "payer": {"partyIdType": "MSISDN", "partyId": payer},
            "payerMessage": f"Send money to {payer}",
            "payeeNote": "Lipila gateway"
        }
        headers = {
            'X-Reference-Id': transaction_id,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'X-Target-Environment': self.x_target_environment,
            'Authorization': self.api_token,
            'Content-Type': self.content_type
        }
        return make_request('POST', url, headers, payload)

    def get_payment_status(self, transaction_id:str) -> Response:
        """Checks the status of a payment transaction.

        Args:
            transaction_d(str): The id used to request payment

        Returns:
            HTTP Response

        """
        url = f"{self.BASE_URL}/collection/v2_0/payment/{transaction_id}"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': self.api_token
        }
        return make_request('GET', url, headers)

    # Disursement methods
    def transfer(self, transaction_id:str, amount: str, payee: str) -> Response:
        """Sends money to a MoMo user.
        Args:
            transaction_id(str): unique uuid4 str
            amount(str): the amount to transfer to payee
            payer(str): MSISDN payee mtn momo enabled number

        Returns:
            HTTP Response
        """
        if not is_deposit_details_valid(amount, payee, transaction_id):
            return Response(status=400, data={'reason': 'Invalid transfer details'})

        url = f"{self.BASE_URL}/disbursement/v1_0/transfer"
        payload = {
            "amount": amount,
            "currency": 'EUR',
            "externalId": 'lipila payment gateway',
            "payee": {"partyIdType": "MSISDN", "partyId": payee},
            "payerMessage": f"Send money to {payee}",
            "payeeNote": "Lipila gateway"
        }
        headers = {
            'X-Reference-Id': transaction_id,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'X-Target-Environment': self.x_target_environment,
            'Authorization': self.api_token,
            'Content-Type': self.content_type
        }
        return make_request('POST', url, headers, payload)

    def get_transaction_status(self, transaction_id:str, transaction: str) -> Response:
        """Gets the status of a disbursement transaction.
            Args:
                transaction_id(str): unique uuid4 str
                transaction(str): transfer or transfer
        """
        url = f"{self.BASE_URL}/disbursement/v1_0/{transaction}/{transaction_id}"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': self.api_token
        }
        return make_request('GET', url, headers)

    def get_account_balance(self) -> Response:
        """Retrieves the account balance from MTN MoMo."""
        url = f"{self.BASE_URL}/disbursement/v1_0/account/balance"
        headers = {
            'X-Target-Environment': self.x_target_environment,
            'Ocp-Apim-Subscription-Key': self.subscription_key,
            'Authorization': self.api_token
        }
        return make_request('GET', url, headers)