from django.db.models import Sum
from decimal import Decimal
from commanddesk.models import Business, Customer, Document
from django.shortcuts import get_object_or_404
from django.http import Http404
from django.contrib.contenttypes.models import ContentType
from lipila.models import LipilaPromotionDiscount, PayLaterTransaction
from .models import Withdrawal, Collection
from django.contrib.auth import get_user_model
User = get_user_model()


def get_wallet_balance(business):
    """
    Retrieves the wallet balance for a given business.
    """
    collections = Collection.objects.filter(company__user__employee=business)
    total_collections = collections.aggregate(
        total=Sum('amount'))['total'] or 0
    total_withdrawals = Withdrawal.objects.filter(
        business=business).aggregate(total=Sum('amount'))['total'] or 0
    return total_collections - total_withdrawals


# def get_total_costs(business):
#     """
#     Retrieves the total costs of all transactions dynamically.
#     """
#     transactions = Transaction.objects.filter(business=business)

#     total_collection_fees = sum(tx.calculate_collection_fee()
#                                 for tx in transactions)
#     total_disbursement_fees = sum(
#         tx.calculate_disbursement_fee() for tx in transactions)
#     total_platform_fees = sum(tx.calculate_platform_fee()
#                               for tx in transactions)
#     total_transfer_fees = sum(tx.calculate_transfer_fee()
#                               for tx in transactions)

#     return {
#         "total_collection_fees": total_collection_fees,
#         "total_disbursement_fees": total_disbursement_fees,
#         "total_platform_fees": total_platform_fees,
#         "total_transfer_fees": total_transfer_fees,
#         "total_cost": total_collection_fees + total_disbursement_fees + total_platform_fees + total_transfer_fees
#     }


def get_bill_to_object(bill_to_id):
    """
    Utility function to retrieve the correct bill_to object.
    """
    # Define the potential models that can be a bill_to
    bill_to_models = [Customer, Business]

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
    return Document.objects.filter(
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
    try:
        return user.payouts.aggregate(total=Sum('amount'))['total'] or 0
    except User.payouts.RelatedObjectDoesNotExist:
        return 0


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
    try:
        discount = LipilaPromotionDiscount.objects.get(
            business=customer
        )

        if discount.is_active():
            # Check if the total payment meets the minimum purchase requirement
            if total_payment >= discount.min_purchase_amount and discount.usage_count < discount.max_purchases:
                discount_value = Decimal(0)

                if discount.discount_type == 'percentage':
                    discount_value = (
                        total_payment * discount.value / Decimal(100)).quantize(Decimal('0.01'))
                elif discount.discount_type == 'fixed':
                    discount_value = discount.value

                # Ensure the discount does not exceed the total payment
                discount_value = min(discount_value, total_payment)

                # Calculate the new total payment after applying the discount
                updated_total = total_payment - discount_value

                return updated_total, discount, True
        return total_payment, Decimal(0), False
    except LipilaPromotionDiscount.DoesNotExist:
        return total_payment, Decimal(0), False


def update_discount_usage_count(discount):
    """
    Update the discount usage count atomically

    Args:
        discount: LipilaPromotioanDiscount object.
    """
    discount = LipilaPromotionDiscount.objects.get(id=discount.id)
    discount.usage_count += 1
    discount.save()
    discount.refresh_from_db()


def get_business_profile(user):
    """
    Fetch the business associated with a user.
    Returns:
        BusinessEntity instance if it exists,
        None otherwise options[Business, School, LoanVendor.
    """
    business_models = [Business]
    for model in business_models:
        try:
            return model.objects.get(owner=user)
        except model.DoesNotExist:
            continue
    return None
