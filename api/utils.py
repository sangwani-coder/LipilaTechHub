"""
Utility Functions
"""
from base64 import b64encode
from rest_framework.response import Response
from uuid import uuid4
import requests
import json

import random
import string


from .models import PaymentRequest, DisbursementRequest

def update_transaction_status(transaction_id, status_update):
    """Update the status of a transaction based on the transaction ID and status update."""
    transaction = (
        PaymentRequest.objects.filter(transaction_id=transaction_id).first() or
        DisbursementRequest.objects.filter(transaction_id=transaction_id).first()
    )

    if transaction:
        transaction.status = "successful" if status_update == "successful" else "failed"
        transaction.save()
        return {"message": status_update}, 200
    else:
        return {"error": "Transaction not found."}, 404
    

def generate_reference():
    """Generate a reference number with two uppercase letters and a 6-digit number."""
    prefix = ''.join(random.choices(string.ascii_uppercase, k=2))  # Two uppercase letters
    digits = ''.join(random.choices(string.digits, k=6))          # Six-digit number
    return f"{prefix}{digits}"


def make_request(method: str, url: str, headers: dict, payload: dict = None) -> Response:
    """Helper method for making HTTP requests to3rd party apis's and handling responses.

    Args:
        method(str): Options [POST, GET, PUT].
        url(str): The url to make the request to.
        headers(dict): HTTP headers.
        payload(dict): Date to be sent in the request.

    Returns:
        HTTP Response.
    """
    try:
        response = requests.request(
            method, url, headers=headers, data=json.dumps(payload) if payload else {})
        response.raise_for_status()
        return response
    except requests.exceptions.HTTPError as err:
        return Response(status=response.status_code, data={'reason': str(err)})
    except Exception as err:
        return Response(status=500, data={'reason': str(err)})

def generate_transaction_id() -> str:
    """
    Generates a unique transaction ID.

    Returns:
      string formated uuidv4.
    """
    return str(uuid4())


def basic_auth(username: str, password: str) -> str:
    """
    generates a Basic Authorization token: we need to encode it to base64 
    and then decode it to acsii as python 3 stores it as a byte string
    params:
        username: momo x_transaction_id
        password: momo apikey
    """
    token = b64encode(f"{username}:{password}".encode('utf-8')).decode("ascii")
    return f'Basic {token}'


def _validate_details(expected_keys: list, *args, **kwargs) -> dict:
    """
    A helper function to validate payment/disbursement details.

    Args:
        expected_keys (list): List of expected keys (e.g. ['amount', 'payer', 'reference']).
        *args (tuple): Positional arguments for the details.
        **kwargs (dict): Keyword arguments for the details.

    Returns:
        dict: A dictionary of the validated details.

    Raises:
        TypeError: If any argument is not a string.
        ValueError: If amount is less than 10 or party_id is not valid.
    """
    try:
        # Combine args into a dictionary using expected keys
        details = {key: value for key, value in zip(expected_keys, args)}

        # Validate that all expected keys are present
        if len(details) != len(expected_keys):
            raise ValueError(
                f"Missing or invalid arguments. Expected {', '.join(expected_keys)}.")

        # Ensure all values are strings
        for key, value in details.items():
            if not isinstance(value, str):
                raise TypeError(f"Argument '{key}' must be a string.")

        # Perform specific validation for 'amount' and party ID length
        if float(details['amount']) < 10.0:
            raise ValueError("Amount must be greater than 10.")
        # Expected second key is the party identifier (payer/payee)
        if len(details[expected_keys[1]]) < 9:
            raise ValueError(
                f"{expected_keys[1].capitalize()} must be 9 digits long.")


    except (AssertionError, KeyError):
        raise ValueError(
            f"Missing or invalid arguments. Expected {', '.join(expected_keys)}.")

    return details


def is_payment_details_valid(*args, **kwargs):
    """
    Validates payment details for a request.

    Args:
        *args (tuple): Positional arguments, expected to be (amount, payer, reference).
        **kwargs (dict): Keyword arguments with keys 'amount', 'payer', and/or 'reference'.

    Returns:
        bool: True if all details are valid, False otherwise.

    Raises:
        TypeError: If any argument is not a string.
        ValueError: If amount is less than 10 or payer ID is not 9 digits long.
    """
    _validate_details(['amount', 'payer'], *args, **kwargs)
    return True


def is_deposit_details_valid(*args, **kwargs):
    """
    Validates deposit details for a disbursement.

    Args:
        *args (tuple): Positional arguments, expected to be (amount, payee, reference).
        **kwargs (dict): Keyword arguments with keys 'amount', 'payee', and/or 'reference'.

    Returns:
        bool: True if all details are valid, False otherwise.

    Raises:
        TypeError: If any argument is not a string.
        ValueError: If amount is less than 10 or payee ID is not 9 digits long.
    """
    _validate_details(['amount', 'payee'], *args, **kwargs)
    return True
