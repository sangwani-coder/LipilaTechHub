"""Defines classes and methods that interact with the airtel momo api"""
import json
from django.conf import settings
from lipila.momo_providers.utils import make_request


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