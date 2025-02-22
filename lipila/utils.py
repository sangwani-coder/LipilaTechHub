from django.utils.timezone import now
from django.db.models import Sum, F
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.contrib.contenttypes.models import ContentType
from django.template.loader import render_to_string
import json
from weasyprint import HTML
from decimal import Decimal

from CommandDesk.utils import calculate_vat
from CommandDesk.models import Invoice, Transaction, Businesse, Customer
from .models import PosTransaction, PayLaterTransaction, LipilaPromotionDiscount
from smartskool.models import School, LoanVendor


def add_transaction(business, amount, transaction_type):
    """
    Adds a transaction (collection or disbursement) for a business.
    """
    return Transaction.objects.create(
        business=business,
        amount=amount,
        transaction_type=transaction_type
    )


def get_total_costs(business):
    """
    Retrieves the total costs of all transactions dynamically.
    """
    transactions = Transaction.objects.filter(business=business)
    
    total_collection_fees = sum(tx.calculate_collection_fee() for tx in transactions)
    total_disbursement_fees = sum(tx.calculate_disbursement_fee() for tx in transactions)
    total_platform_fees = sum(tx.calculate_platform_fee() for tx in transactions)
    total_transfer_fees = sum(tx.calculate_transfer_fee() for tx in transactions)

    return {
        "total_collection_fees": total_collection_fees,
        "total_disbursement_fees": total_disbursement_fees,
        "total_platform_fees": total_platform_fees,
        "total_transfer_fees": total_transfer_fees,
        "total_cost": total_collection_fees + total_disbursement_fees + total_platform_fees + total_transfer_fees
    }


def get_bill_to_object(bill_to_id):
    """
    Utility function to retrieve the correct bill_to object.
    """
    # Define the potential models that can be a bill_to
    bill_to_models = [Customer, Businesse]
    
    for model in bill_to_models:
        try:
            return get_object_or_404(model, id=bill_to_id)
        except Http404:
            continue
    raise Http404("No matching customer or business found.")


def get_invoices_for_bill_to(bill_to_object):
    """
    Retrieve invoices billed to user
    """
    content_type = ContentType.objects.get_for_model(bill_to_object.__class__)
    return Invoice.objects.filter(
        bill_to_content_type=content_type,
        bill_to_object_id=bill_to_object.id
    )


def total_payments(user):
    """
    Get the total amount of payments made by a user.
    Args:
        user: User instance.
    Returns:
        Decimal.
    """
    return user.pay_outs.aggregate(total=Sum('amount'))['total'] or 0


def can_business_offer_credit(business, amount):
    settings = business.pay_later_settings
    total_credit_used = PayLaterTransaction.objects.filter(
        business=business,
        status='PENDING'
    ).aggregate(total=Sum('amount'))['total'] or 0
    return total_credit_used + amount <= settings.max_credit_limit


def can_user_purchase(user, amount):
    account = user.pay_later_account
    return account.available_credit >= amount


def create_pay_later_transaction(user, business, amount):
    if not can_user_purchase(user, amount):
        raise ValueError("Insufficient credit limit.")
    if not can_business_offer_credit(business, amount):
        raise ValueError("Business credit limit exceeded.")

    transaction = PayLaterTransaction.objects.create(
        user=user,
        business=business,
        amount=amount
    )
    user.pay_later_account.outstanding_balance += amount
    user.pay_later_account.save()
    return transaction


def repay_credit(user, amount):
    account = user.pay_later_account
    if amount > account.outstanding_balance:
        raise ValueError("Repayment amount exceeds outstanding balance.")
    account.outstanding_balance -= amount
    account.save()


def apply_discount(customer, total_payment):
    """
    Applies a discount to a customer's total payment if eligible.
    
    Parameters:
        customer (Business): The business for which the discount is being applied.
        total_payment (Decimal): The original total payment amount.
    
    Returns:
        tuple: (updated_total_payment, discount_value, discount_applied_flag)
    """
    active_discounts = LipilaPromotionDiscount.objects.filter(
        business=customer,
        start_time__lte=now(),
        end_time__gte=now(),
    ).order_by('-value')  # Prioritize higher discounts

    for discount in active_discounts:
        # checf if discoutn is active
        if discount.is_active():
            # Check if the total payment meets the minimum purchase requirement
            if total_payment >= discount.min_purchase_amount and discount.usage_count < discount.max_purchases:
                discount_value = Decimal(0)

                if discount.discount_type == 'percentage':
                    discount_value = (total_payment * discount.value / Decimal(100)).quantize(Decimal('0.01'))
                elif discount.discount_type == 'fixed':
                    discount_value = (discount.value / discount.max_purchases).quantize(Decimal('0.01'))

                # Ensure the discount does not exceed the total payment
                discount_value = min(discount_value, total_payment)

                # Update the discount usage count atomically
                LipilaPromotionDiscount.objects.filter(id=discount.id).update(usage_count=F('usage_count') + 1)

                # Calculate the new total payment after applying the discount
                updated_total = total_payment - discount_value

                return updated_total, discount_value, True

    # No discount applied
    return total_payment, Decimal(0), False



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


def generate_pdf_receipt(business, transaction, receipt_type='Original'):
    """
    Generate a PDF receipt for a transaction.
    Args:
    business (Businesse): The business entity for which the receipt is generated.
    transaction (Transaction): The transaction details to be included in the receipt.
    receipt_type (str, optional): The type of receipt to generate (e.g., 'Original', 'Copy'). Defaults to 'Original'.

    Returns:
        PDF file.
    """
    
    report_generated_time = now
    context = {
        "receipt_type": receipt_type,
        "receipt_number": transaction.reference,
        "business": business,
        "transaction": transaction,
        "report_generated_time": report_generated_time,
    }
    html = render_to_string("receipt.html", context)
    pdf = HTML(string=html).write_pdf()
    return pdf


def generate_pdf_invoice(business, invoice):
    """
    Generate invoice
    Args:
        business (Businesse): The business entity for which the receipt is generated.
        invoice (Invoice): The invoice details to be included in the receipt.

    Returns:
        PDF file.
    """
    # calculate VAT
    if invoice.tax_calc_type == 'forward':
        net_amount = invoice.total_amount
        response = calculate_vat(net_amount=invoice.total_amount, vat_rate=invoice.tax)
    if invoice.tax_calc_type == 'reverse':
        total_amount = invoice.total_amount
        response = calculate_vat(total_price=invoice.total_amount, vat_rate=invoice.tax, mode='reverse')
    discount = 0
    tax = 0
    context = {
        "business": business,
        "invoice": invoice,
        "items": invoice.items.all(),
        "discount": discount,
        'tax_amount': response['vat_amount'],
        'net_amount': response['net_amount'],
        'total_price': response['total_price'],
    }
    html = render_to_string("invoice_download.html", context)
    pdf = HTML(string=html).write_pdf()
    return pdf


def generate_transactions_statement_pdf(business, transactions, period=[]):
    """
    Generate a PDF statement for a business's transactions.
    Args:
        business: BusinessEntity instance.
        transactions: QuerySet of Transaction instances.
        period: List containing the start and end dates of the period.
    Returns:
        PDF file.
    """
    report_generated_time = now()
    context = {
        "period": period,
        "report_generated_time": report_generated_time, 
        "business": business,
        "transactions": transactions,
    }
    html = render_to_string("transactions_statement_template.html", context)
    
    # Configure PDF options
    pdf = HTML(string=html).write_pdf(
        stylesheets=[],  # Add custom CSS files if needed
        presentational_hints=True,  # Improve rendering
        optimize_size=('fonts', 'images', 'content'),  # Optimize PDF size
        size=('A4', 'portrait'),  # Set page size
        margins={
            'top': '0.5in',
            'right': '0.5in',
            'bottom': '0.5in',
            'left': '0.5in',
        },
    )
    return pdf