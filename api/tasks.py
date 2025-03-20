# tasks.py

from celery import shared_task, Celery
from .models import PaymentRequest, DisbursementRequest
from .momo import MtnMomo
from django.conf import settings

# celery = Celery('tasks', broker='amqp://guest@localhost//') #!
# import os

# os.environ[ 'DJANGO_SETTINGS_MODULE' ] = "lipila_rest_api.settings"

@shared_task
def check_pending_transactions():
    """Periodic task to check the status of pending transactions."""

    # Get all pending PaymentRequests and DisbursementRequests
    pending_payments = PaymentRequest.objects.filter(status="pending")
    pending_disbursements = DisbursementRequest.objects.filter(status="pending")

    for transaction in pending_payments:
        check_transaction_status(transaction, is_disbursement=False)

    for transaction in pending_disbursements:
        check_transaction_status(transaction, is_disbursement=True)


def check_transaction_status(transaction, is_disbursement):
    """Helper function to check and update transaction status."""
    mtn_momo = MtnMomo(transaction.user_reference_id)
    
    # Choose the correct status check method
    if is_disbursement:
        response = mtn_momo.get_transaction_status(transaction.transaction_id, 'deposit')
    else:
        response = mtn_momo.get_payment_status(transaction.transaction_id)
    
    # Update transaction status based on MTN response
    if response.status_code == 200:
        transaction_status = response.json().get('status', 'UNKNOWN')
        transaction.status = "SUCCESS" if transaction_status == 'successful' else "failed"
        transaction.save()
