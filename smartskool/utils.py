from .models import SchoolTeacherSponsor, Payment
from CommandDesk.models import Transaction
from django.db import models
import requests
import json

from django.db.models import Sum, Q, Case, When, Value, F, DecimalField


def total_amount_by_school(school):
    """
    Calculates the total amount of transactions for a given school.

    Args:
        school: The School instance.

    Returns:
        The total amount of transactions for the school.
    """

    total_amount = Transaction.objects.filter(payment__school=school).aggregate(
        total=Sum('amount')
    )['total']

    return total_amount or 0


def calculate_total_outstanding_amount(school):
    """
    Calculate the total outstanding amount for a specific school, considering payments without transactions.
    """

    outstanding_payments = Payment.objects.filter(school=school).annotate(
        # Default to 0 if no transactions
        total_paid=Sum('transactions__amount', default=0),
        calculated_status=Case(
            When(total_paid=0, then=Value('unpaid')),
            When(Q(total_paid__lt=F('amount_due')),
                 then=Value('partially_paid')),
            When(Q(total_paid__gte=F('amount_due')), then=Value('fully_paid')),
            default=Value('unpaid'),
            output_field=models.CharField()
        )
    ).exclude(
        calculated_status='fully_paid'
    )

    total_outstanding_amount = outstanding_payments.aggregate(
        total_outstanding=Sum(
            F('amount_due') - F('total_paid'),
            output_field=DecimalField()
        )
    )

    return total_outstanding_amount['total_outstanding'] or 0


def send_payment_request_to_api(amount, reference, payment_details):
    url = payment_details['url']
    payload = json.dumps({
        "payer": payment_details['payer_msisdn'],
        "amount": amount,
        "user_reference_id": payment_details['payment_id'],
        "wallet_type": payment_details['wallet_type']
    })
    headers = {
        'Content-Type': 'application/json'
    }

    try:
        response = requests.request("POST", url, headers=headers, data=payload)
        response_data = response.json()
        if response.status_code == 201:
            return {
                "success": True,
                "reference": response_data.get("transaction_id"),
            }
        return {"success": False, "error": response_data.get("message")}
    except requests.RequestException as e:
        return {"success": False, "error": str(e)}


def get_all_sponsors(self, school):
    sponsors = SchoolTeacherSponsor.objects.filter(
        school=school, role="sponsor")
    return sponsors


def get_student_sponsored(self, sponsor):
    sponsored_students = SchoolTeacherSponsor.objects.get(
        user=sponsor, role="sponsor").sponsored_students.all()
    return sponsored_students
