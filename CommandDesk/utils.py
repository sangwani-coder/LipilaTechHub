
from django.db.models import Sum
from django.contrib.auth.models import User

from .models import Collection, Withdrawal, Balance
from django.utils.timezone import now
# Get today's date
today = now().date()
import random
from django.contrib.contenttypes.models import ContentType
import uuid
from django.db import transaction
from rest_framework.exceptions import ValidationError

@transaction.atomic
def initiate_withdrawal(user, amount, account, reference):
    try:
        balance = Balance.objects.get(user=user)
        if float(balance.available_balance) < float(amount):
            raise ValidationError("Insufficient funds for withdrawal.")

        # Create a withdrawal
        withdrawal = Withdrawal.objects.create(
            owner=user,
            amount=amount,
            account=account,
            reference=reference,
            status='pending'
        )
        # Deduct the balance
        # balance.available_balance -= amount
        # balance.save()
        return withdrawal
    except Balance.DoesNotExist:
        raise ValidationError("User balance not found.")

@transaction.atomic
def create_transaction(owner, related_entity, amount, payer_msisdn, description=None):
    """
    Create a transaction for a given user.
    args:
        owner: The User instance.
        related_entity: The entity the transaction is related to.
        amount: The amount of the transaction.
        payer_msisdn: The payer's mobile number.
        description: The description of the transaction.
    returns:
        The created Collection instance.       
    """
    content_type = ContentType.objects.get_for_model(related_entity)
    reference = f"TXN{random.randint(100000, 999999)}"
    transaction = Collection.objects.create(
        owner=owner,
        content_type=content_type,
        amount = amount,
        object_id=related_entity.id,
        payer_msisdn=payer_msisdn,
        description=description,
        reference=reference,
        status='processing'
    )
    return transaction

def update_transaction_status(reference, status_update):
    """Update the status of a transaction based on the reference and status update."""
    transaction = Collection.objects.filter(reference=reference).first()

    if transaction:
        transaction.status = "successful" if status_update == "successful" else "failed"
        transaction.save()
        return {"message": "Collection status updated successfully."}, 200
    else:
        return {"error": "Collection not found."}, 404


def total_collected_for_user(user: User)-> int:
    """
    Calculates the total transactions for a given user.

    Args:
        user: The User instance.
        period: The period to calculate totals. options [all, today]

    Returns:
        The total number of successful transactions for the user.
    """
    total = Collection.objects.filter(owner=user, status='successful').count()

    return total or 0


def total_amount_collected_for_user(user: User, period: str)-> int:
    """
    Calculates the total amount of transactions for a given user.

    Args:
        user: The User instance.
        period: The period to calculate totals. options [all, today]

    Returns:
        The total amount of successful  transactions for the user.
    """

    if period == 'all':
        total_amount = Collection.objects.filter(owner=user, status='successful').aggregate(
            total=Sum('amount')
        )['total']
    elif period == 'today':
        # Filter transactions for today
        total_amount = Collection.objects.filter(
            owner=user,
            status='successful',
            created_at__date=today
        ).aggregate(total=Sum('amount'))['total']

    return total_amount or 0


def total_withdrawn_for_user(user: User, period: str)-> int:
    """
    Calculates the total amount withdrawn for a given user.

    Args:
        user: The User instance.
        period: The period to calculate totals. options [all, today]

    Returns:
        The total amount of transactions for the user.
    """

    if period == 'all':
        total_amount = Withdrawal.objects.filter(owner=user, status='successful').aggregate(
            total=Sum('amount')
        )['total']
    elif period == 'today':
        # Filter transactions for today
        total_amount = Withdrawal.objects.filter(
            owner=user,
            status='successful',
            created_at__date=today
        ).aggregate(total=Sum('amount'))['total']

    return total_amount or 0
