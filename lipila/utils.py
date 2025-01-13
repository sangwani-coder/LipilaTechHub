from .models import Businesse, PosTransaction
from smartskool.models import School, LoanVendor
from weasyprint import HTML
from django.template.loader import render_to_string
import json

def get_user_business(user):
    """
    Fetch the business associated with a user.
    Returns:
        BusinessEntity instance if it exists, None otherwise.
    """
    business_models = [School, LoanVendor, Businesse]
    for model in business_models:
        try:
            return model.objects.get(owner=user)
        except model.DoesNotExist:
            continue
    return None


def save_pos_transaction(business, items, cost, cash, change):
    """
    Save a POS transaction.
    Args:
        business: BusinessEntity instance.
        items: JSON object containing the items in the transaction.
        cost: Decimal.
        cash: Decimal.
        change: Decimal.
    Returns:
        PosTransaction instance.
    """
    transaction = PosTransaction.objects.create(
        business=business,
        item=items,
        cost=cost,
        cash=cash,
        change=change
    )
    return transaction


def generate_pdf_receipt(transaction):
    """
    Generate a PDF receipt for a POS transaction.
    Args:
        transaction: PosTransaction instance.
    Returns:
        PDF file.
    """
    context = {
        "receipt_number": transaction.receipt_number,
        "tpin": transaction.business.tax_id_number,
        "business": transaction.business.name,
        "cash": transaction.cash,
        "change": transaction.change,
        "cost": transaction.cost,
        "items": json.loads(transaction.item),
        "payment_method": "Cash",
        "created_at": transaction.created_at,
    }
    html = render_to_string("receipt_template.html", context)
    pdf = HTML(string=html).write_pdf()
    return pdf
