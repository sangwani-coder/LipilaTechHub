from django.db.models import Sum
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils.timezone import now
from django.utils import timezone
from decimal import Decimal
from .models import Transaction, Customer, Businesse, Promotion
from api.utils import generate_reference
from api.models import PaymentRequest, DisbursementRequest
# Get today's date
today = now().date()


# def get_eligible_promotions(business, transaction_amount, date=None):
#     today = timezone.now().date() if not date else date
    
#     promotions = Promotion.objects.filter(
#         start_date__lte=today,
#         end_date__gte=today
#     ).filter(
#         models.Q(all_businesses=True) |
#         models.Q(eligible_businesses=business)
#     ).filter(
#         models.Q(min_transaction_amount__isnull=True) |
#         models.Q(min_transaction_amount__lte=transaction_amount)
#     )
    
#     return [p for p in promotions if p.check_day_eligibility(date)]

def recent_activities(user, limit=5):
    """
    Get the most recent activities for a given user.Related to
    Document, Customer creation.
    Args:
        user: The User instance.
        limit: The number of activities to return.
    Returns:
        A list of the most recent activities for the user.
    """
    # get documents created today
    documents = user.documents.filter(created_at__date=today).order_by("-created_at")[:limit]
    transactions = Transaction.objects.filter(owner=user).order_by("-created_at")[:limit]
    business = Businesse.objects.get(owner=user)
    customers = Customer.objects.filter(business=business).order_by("-created_at")[:limit]

    activities = list(documents) + list(transactions) + list(customers)
    activities.sort(key=lambda x: x.created_at, reverse=True)
    return activities[:limit]

def calculate_vat(net_amount=None, total_price=None, vat_rate=0.16, mode="forward"):
    """
    Calculate VAT and related amounts based on the specified mode.

    Args:
        net_amount (float): The price excluding VAT (required for forward calculation).
        total_price (float): The total price including VAT (required for reverse calculation).
        vat_rate (float): The VAT rate as a decimal (e.g., 16% = 0.16).
        mode (str): The calculation mode ("forward" or "reverse").

    Returns:
        dict: A dictionary object keys[net_amount, vat_amount, total_price] with the calculated amounts.
    Raises:
        ValueError: If neither net_amount nor total_price is provided or if an invalid mode is specified.
    """

    if mode == "forward":
        if net_amount is None:
            raise ValueError("net_amount is required for forward calculation.")
        # Forward calculation: net_amount -> total_price
        vat_amount = net_amount * Decimal(vat_rate/100)
        total_price = net_amount + vat_amount
    elif mode == "reverse":
        if total_price is None:
            raise ValueError("total_price is required for reverse calculation.")
        # Reverse calculation: total_price -> net_amount
        net_amount = total_price / (1 + Decimal(vat_rate/100))
        vat_amount = total_price - net_amount
    else:
        raise ValueError("Invalid mode. Use 'forward' or 'reverse'.")

    return {
        "net_amount": round(net_amount, 2),  # Round to 2 decimal places
        "vat_amount": round(vat_amount, 2),  # Round to 2 decimal places
        "total_price": round(total_price, 2),  # Round to 2 decimal places
    }

def request_withdrawal(
    user: User, amount: str, payee_msisdn: str, wallet_type: str
) -> Transaction:
    """
    Request a withdrawal for a given user.
    Args:
        user: The User instance.
        amount: The amount to withdraw.
        payee_msisdn: The account number to withdraw to.
        wallet_type: The wallet type to withdraw from.
    Raises:
        ValueError: If the user has insufficient balance.
    Returns:
        The created withdrawal instance.
    """
    if float(Transaction.get_available_balance(user)) < float(amount):
        raise ValueError("Insufficient balance for withdrawal.")

    withdrawal = Transaction.objects.create(
        owner=user,
        amount=amount,
        transaction_type="withdrawal",
        status="pending",
        payee_msisdn=payee_msisdn,
        wallet_type=wallet_type,
        reference=generate_reference(),
    )
    return withdrawal


def process_withdrawal(withdrawal):
    """
    Processes a withdrawal request if it is pending and the owner has sufficient balance.
    Args:
        withdrawal (Withdrawal): The withdrawal request to be processed.
    Raises:
        ValueError: If the withdrawal status is not "pending".
        ValueError: If the owner's available balance is less than the withdrawal amount.
    Returns:
        True if sufficient balance
    """

    if withdrawal.status != "pending":
        return False, "Only pending withdrawals can be processed."

    if Transaction.get_available_balance(withdrawal.owner) < withdrawal.amount:
        return False, "Insufficient balance."

    return True, "Sufficient Balance"


@transaction.atomic
def create_transaction(
    payee,
    related_entity,
    amount,
    payer_msisdn,
    reference,
    wallet_type,
    payer=None,
    payee_msisdn=None,
    description=None,
    transaction_type="collection",
    status="pending",
):
    """
    Create a transaction for a given user.
    args:
        owner: The User instance.
        related_entity: The entity the transaction is related to.
        amount: The amount of the transaction.
        payer_msisdn: The payer's mobile number.
        reference: The reference for the transaction.
        wallet_type: The wallet type for the transaction. options [mtn, airtel]
        payer: The payer's User instance.
        description: The description of the transaction.
        transaction_type: The type of transaction. options [collection, disbursement, withdrawal]
        status: The status of the transaction. options [pending, successful, failed]
    returns:
        The created Transaction instance.
    """

    content_type = ContentType.objects.get_for_model(related_entity)
    transaction = Transaction.objects.create(
        owner=payee,
        content_type=content_type,
        amount=amount,
        object_id=related_entity.id,
        payer_msisdn=payer_msisdn,
        payer=payer,
        payee_msisdn=payee_msisdn,
        description=description,
        wallet_type=wallet_type,
        reference=reference,
        status=status,
        transaction_type=transaction_type,
    )

    return transaction


def update_transaction_status(reference: str, status_update: str):
    """
    Update the status of a transaction based on the reference and type.
    Args:
        reference: unique transaction ID for each transaction
        transaction_type: options [collection, disbursement]
    """
    try:
        transaction = Transaction.objects.get(reference=reference)
        transaction.status = "successful" if status_update == "SUCCESSFUL" else "failed"
        transaction.save()
        return True, "Transaction updated successfully."
    except Transaction.DoesNotExist:
        message = f"Transaction with reference {reference} not found."
        return False, message
        
        
def total_collected_for_user(user: User) -> int:
    """
    Calculates the total collection transactions for a given user.

    Args:
        user: The User instance.
        period: The period to calculate totals. options [all, today]

    Returns:
        The total number of successful transactions for the user.
    """
    total = Transaction.objects.filter(
        owner=user, status="successful", transaction_type="collection"
        ).count()

    return total or 0


def total_amount_collected_for_user(user: User, period: str) -> int:
    """
    Calculates the total amount of collection transactions for a given user.

    Args:
        user: The User instance.
        period: The period to calculate totals. options [all, today]

    Returns:
        The total amount of successful collection transactions for the user.
    """

    if period == "all":
        total_amount = Transaction.objects.filter(
            owner=user, status="successful",transaction_type="collection"
        ).aggregate(total=Sum("amount"))["total"]
    elif period == "today":
        # Filter transactions for today
        total_amount = Transaction.objects.filter(
            owner=user, status="successful", created_at__date=today, transaction_type="collection"
        ).aggregate(total=Sum("amount"))["total"]

    return total_amount or 0


def total_withdrawn_for_user(user: User, period: str) -> int:
    """
    Calculates the total amount withdrawn for a given user.

    Args:
        user: The User instance.
        period: The period to calculate totals. options [all, today]

    Returns:
        The total amount of transactions for the user.
    """

    if period == "all":
        total_amount = Transaction.objects.filter(
            owner=user, status="successful", transaction_type="withdrawal"
        ).aggregate(total=Sum("amount"))["total"]
    elif period == "today":
        # Filter transactions for today
        total_amount = Transaction.objects.filter(
            owner=user, status="successful", created_at__date=today, transaction_type="withdrawal"
        ).aggregate(total=Sum("amount"))["total"]

    return total_amount or 0


def total_costs_for_business(owner):
    """
    Calculates the total business costs for collections that haven't been withdrawn yet
    and estimates the disbursement cost for that amount.

    Args:
        owner: The owner (business) for whom to calculate the costs.

    Returns:
        Tuple of aggregated costs (collection_costs, estimated_disbursement_costs, platform_costs).
    """
    collection_percentage = Decimal(0.03)  # 3% of total collections
    disbursement_percentage = Decimal(0.02)  # 2% of total disbursements
    platform_cost_per_txn = Decimal(0.1)  # 10 Ngwee per transaction

    # Get total successful collections
    total_collections = Transaction.get_total_collections(owner)

    # Get total successful withdrawals
    total_withdrawn = Transaction.get_total_withdrawals(owner)

    # Compute the remaining balance that can be withdrawn
    pending_withdrawable_amount = total_collections - total_withdrawn

    # Calculate costs only on collections that haven't been withdrawn yet
    collection_costs = round(pending_withdrawable_amount * collection_percentage, 2)
    estimated_disbursement_costs = round(pending_withdrawable_amount * disbursement_percentage, 2)

    # Calculate platform costs based on pending withdrawals (assuming 1 transaction per withdrawal)
    platform_costs = round((
        Transaction.objects.filter(
            owner=owner, transaction_type="collection", status="successful"
        ).count()
    ) * platform_cost_per_txn, 2)

    return collection_costs, estimated_disbursement_costs, platform_costs
