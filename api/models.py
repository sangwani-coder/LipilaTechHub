from django.db import models
from django.conf import settings

TRANSACTION_STATUS = (
    ('PROCESSING', 'PROCESSING'),
    ('PENDING', 'PENDING'),
    ('SUCCESSFUL', 'SUCCESSFUL'),
    ('FAILED', 'FAILED'),
    ('UNKNOWN', 'UNKNOWN'),
)

WALLET_TYPE = (
    ('AIRTEL', 'AIRTEL'),
    ('MTN', 'MTN')
)


class PaymentRequest(models.Model):
    api_user = models.ForeignKey(settings.AUTH_USER_MODEL,
                                 related_name='payments',
                                 on_delete=models.CASCADE,
                                 null=True, blank=True)
    wallet_type = models.CharField(
        max_length=10, choices=WALLET_TYPE) # airtel  or mtn, in future visa etc
    payer = models.CharField(max_length=15)  # payer Mobile number in MSISDN format
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=50, null=True, blank=True)
    user_reference_id = models.CharField(max_length=100, unique=False)
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    
class DisbursementRequest(models.Model):
    """Stores disbursement data"""
    api_user = models.ForeignKey(settings.AUTH_USER_MODEL,
                                 related_name='disbursements',
                                 on_delete=models.CASCADE,
                                 null=True, blank=True)
    wallet_type = models.CharField(
        max_length=10, choices=WALLET_TYPE)  # airtel  or mtn, in future visa etc
    payee = models.CharField(max_length=15)  # payee Mobile number in MSISDN format
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=50, null=True, blank=True)
    user_reference_id = models.CharField(max_length=100, unique=False)
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(
        max_length=20, choices=TRANSACTION_STATUS, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)