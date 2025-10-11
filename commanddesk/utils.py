from django.db.models import Sum
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils.timezone import now
from django.utils import timezone
from django.db.models import Q
from decimal import Decimal
from .models import Customer, Business, Promotion
from api.utils import generate_reference
from django.contrib.auth import get_user_model
User = get_user_model()
today = now().date()


def get_eligible_promotions(business, transaction_amount, date=None):
    today = timezone.now().date() if not date else date
    
    promotions = Promotion.objects.filter(
        start_date__lte=today,
        end_date__gte=today
    ).filter(
        Q(all_businesses=True) |
        Q(eligible_businesses=business)
    ).filter(
        Q(min_transaction_amount__isnull=True) |
        Q(min_transaction_amount__lte=transaction_amount)
    )
    
    return [p for p in promotions if p.check_day_eligibility(date)]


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
