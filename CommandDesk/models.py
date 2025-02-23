from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth import get_user_model
import random
import uuid
from django.utils.translation import gettext_lazy as _
from django.utils.timezone import now
from .globals import PROVINCES, DISTRICTS
from api.models import WALLET_TYPE

User = get_user_model()


class BaseEntityManager(models.Manager):
    def generate_unique_id(self):
        while True:
            unique_id = f"{random.randint(100000, 999999)}"
            if not self.model.objects.filter(unique_id=unique_id).exists():
                return unique_id


class BusinessEntity(models.Model):
    """
    Abstract base model for entities like School, Business, and AppRegistration.
    """

    objects = BaseEntityManager()
    unique_id = models.CharField(
        max_length=6, unique=True, editable=False, blank=True
    )  # 6-digit unique ID
    name = models.CharField(max_length=255)
    district = models.CharField(
        max_length=100, choices=DISTRICTS, blank=True, null=True
    )
    province = models.CharField(
        max_length=100, choices=PROVINCES, blank=True, null=True
    )
    address = models.TextField()
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    website = models.URLField(blank=True, null=True)
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="%(class)s_entities",
        verbose_name="Administrator",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self.name} - {self.unique_id}"


User = get_user_model()


class Transaction(models.Model):
    TRANSACTION_TYPE_CHOICES = [
        ("collection", "Collection"),
        ("withdrawal", "Withdrawal"),
        ("disbursement", "Disbursement"),
    ]
    TRANSACTION_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("successful", "Successful"),
        ("failed", "Failed"),
        ("rejected", "Rejected"),
    ]

    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="transactions"
    )
    payer = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="payouts"
    )
    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, null=True, blank=True
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    related_entity = GenericForeignKey("content_type", "object_id")

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=100, unique=True)
    payer_msisdn = models.CharField(max_length=10, null=True, blank=True)
    payee_msisdn = models.CharField(max_length=10, null=True, blank=True)
    description = models.CharField(max_length=250, null=True, blank=True)

    transaction_type = models.CharField(max_length=15, choices=TRANSACTION_TYPE_CHOICES)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS_CHOICES, default="pending"
    )
    wallet_type = models.CharField(
        max_length=10,
        choices=[("airtel", "Airtel"), ("mtn", "MTN")],
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.transaction_type.capitalize()} - {self.owner} - {self.amount}"

    def save(self, *args, **kwargs):
        """
        Automatically handle business logic when a transaction is successful.
        """
        if self.status == "successful" and self.transaction_type == "withdrawal":
            if self.get_available_balance(self.owner) < self.amount:
                raise ValueError("Insufficient balance for withdrawal.")

        super().save(*args, **kwargs)

    @staticmethod
    def get_total_collections(user):
        """
        Returns the total amount of successful collections for a user.
        """
        return (
            Transaction.objects.filter(
                owner=user, transaction_type="collection", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_total_collections_for_period(user, start_date, end_date):
        """
        Returns the total amount of successful collections for a user within a specified period.
        """
        return (
            Transaction.objects.filter(
                owner=user,
                transaction_type="collection",
                status="successful",
                created_at__range=[start_date, end_date],
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_total_payments(user):
        """
        Returns the total amount of successful payments for a user.
        """
        return (
            Transaction.objects.filter(
                payer=user, transaction_type="payment", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_total_disbursements(user):
        """
        Returns the total amount of successful disbursements for a user.
        """
        return (
            Transaction.objects.filter(
                owner=user, transaction_type="disbursement", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )

    @staticmethod
    def get_available_balance(user):
        """
        Calculates the dynamically available balance: Total Collections - Total Disbursements.
        """
        return Transaction.get_total_collections(
            user
        ) - Transaction.get_total_disbursements(user)

    @staticmethod
    def get_total_withdrawals(user):
        """
        Returns the total amount of successful withdrawals for a user.
        """
        return (
            Transaction.objects.filter(
                owner=user, transaction_type="withdrawal", status="successful"
            ).aggregate(models.Sum("amount"))["amount__sum"]
            or 0
        )


class Businesse(BusinessEntity):
    BUSINESS_CATEGORY = (
        ("school", "School"),
        ("restaurant", "Restaurant"),
        ("retail", "Retail"),
        ("service", "Service"),
        ("grocery", "Grocery"),
        ("finance", "Finance"),
        ("other", "Other"),
    )
    nickname = models.CharField(max_length=100, blank=True, null=True)
    category = models.CharField(max_length=20, choices=BUSINESS_CATEGORY)
    tax_id_number = models.CharField(max_length=100, blank=True, null=True)
    pacra_registration_number = models.CharField(max_length=100, blank=True, null=True)
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    bank_account_number = models.CharField(max_length=100, blank=True, null=True)
    bank_branch = models.CharField(max_length=100, blank=True, null=True)
    bank_account_name = models.CharField(max_length=100, blank=True, null=True)
    pay_later_enabled = models.BooleanField(default=False)
    discount_enabled = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_premium = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    mobile_money_number = models.CharField(max_length=15, blank=True, null=True)
    mobile_money_account_name = models.CharField(max_length=100, blank=True, null=True)
    logo = models.ImageField(upload_to='business_logos/', blank=True, null=True)
    
    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = Businesse.objects.generate_unique_id()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name}"


class Bill(BusinessEntity):
    bill_to = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='bills')
    bill_number = models.CharField(max_length=50, unique=False)
    reference = models.CharField(max_length=50, null=True, blank= True)
    created_at = models.DateTimeField(auto_now_add=True)
    from_date = models.DateTimeField()
    to_date = models.DateTimeField()
    status = models.CharField(
        max_length=10,
        choices=[("pending", "Pending"), ("paid", "Paid")],
        default="pending",
    )
    items = GenericRelation("InvoiceItem", related_query_name="invoice")

    @property
    def total_amount(self):
        # Calculate the total amount by summing up all items
        return sum(item.total_amount for item in self.items.all())

    def __str__(self):
        return f"{self.bill_number} - {self.amount}"

    def save(self, *args, **kwargs):
        if not self.bill_number:
            self.bill_number = Bill.objects.generate_unique_id()
        super().save(*args, **kwargs)


class Customer(models.Model):
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='customers')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=10, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Discount(models.Model):
    DISCOUNT_TYPES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
    value = models.DecimalField(max_digits=6, decimal_places=2)  # e.g., 10 for 10% or 50 for K50
    
    def __str__(self):
        if self.discount_type == 'fixed':
            return f"({self.value}ZMW)"
        return f"({self.value}%)"


class Invoice(models.Model):
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )
    TAX_CALCULATION_CHOICES = (
            ('reverse', 'reverse'),
            ('forward', 'forward'),
        )
    
    class InvoiceStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        PAID = "PAID", _("Paid")
        CANCELLED = "CANCELLED", _("Cancelled")

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    invoice_number = models.CharField(
        max_length=12, unique=True, editable=False
    )  # User-friendly number
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="invoices"
    )
    customer = models.ForeignKey(
        "Customer", on_delete=models.SET_NULL, null=True, related_name="invoices"
    )
    name = models.CharField(max_length=255, verbose_name="Invoice Title")
    description = models.TextField(blank=True, null=True)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    due_date = models.DateTimeField(blank=True, null=True)
    status = models.CharField(
        max_length=10, choices=InvoiceStatus.choices, default=InvoiceStatus.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateField(blank=True, null=True)
     # Add a related_name to access items
    items = GenericRelation("InvoiceItem", related_query_name="invoice")
    tax_calc_type = models.CharField(max_length=10, choices=TAX_CALCULATION_CHOICES, default='forward')
    tax = models.PositiveIntegerField(default=0)
    discount = models.ForeignKey(Discount, default=1, on_delete=models.CASCADE)


    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.name}"

    @property
    def total_amount(self):
        # Calculate the total amount by summing up all items
        return sum(item.total_amount for item in self.items.all())

    @property
    def is_overdue(self):
        return (
            self.due_date
            and now() > self.due_date
            and self.status == self.InvoiceStatus.PENDING
        )

    def save(self, *args, **kwargs):
        # Generate a short invoice number if it doesn't exist
        if not self.invoice_number:
            last_invoice = Invoice.objects.order_by("id").last()
            new_number = 1 if not last_invoice else last_invoice.id + 1
            self.invoice_number = f"LIP-{new_number:06d}"  # Format as LIP-000001
        super().save(*args, **kwargs)


class Quote(models.Model):
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )

    class QuoteStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        SENT = "SENT", _("Sent")
        ACCEPTED = "ACCEPTED", _("Accepted")
        DECLINED = "DECLINED", _("Declined")


    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    invoice_number = models.CharField(
        max_length=12, unique=True, editable=False
    )  # User-friendly number
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="quotes"
    )
    customer = models.ForeignKey(
        "Customer", on_delete=models.SET_NULL, null=True, related_name="quotes"
    )
    name = models.CharField(max_length=255, verbose_name="Invoice Lable", blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    due_date = models.DateTimeField(blank=True, null=True) # Valid to
    status = models.CharField(
        max_length=10, choices=QuoteStatus.choices, default=QuoteStatus.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
     # Add a related_name to access items
    items = GenericRelation("InvoiceItem", related_query_name="quote")
    tax_calc_type = models.CharField(max_length=10, choices=Invoice.TAX_CALCULATION_CHOICES, default='forward')
    tax = models.PositiveIntegerField(default=0)
    discount = models.ForeignKey(Discount, default=1, on_delete=models.CASCADE)

    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.name}"

    @property
    def total_amount(self):
        # Calculate the total amount by summing up all items
        return sum(item.total_amount for item in self.items.all())

    @property
    def is_overdue(self):
        return (
            self.due_date
            and now() > self.due_date
            and self.status == self.QuoteStatus.SENT
        )

    def save(self, *args, **kwargs):
        # Generate a short quote number if it doesn't exist
        if not self.invoice_number:
            last_quote = Quote.objects.order_by("id").last()
            new_number = 1 if not last_quote else last_quote.id + 1
            self.invoice_number = f"LIP-{new_number:06d}"  # Format as LIP-000001
        super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    # Generic Foreign Key fields
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    # Item fields
    name = models.CharField(max_length=255, verbose_name="Item Name")
    description = models.CharField(max_length=255, blank=True, null=True)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

    def __str__(self):
        return f"{self.description} - {self.quantity} x {self.unit_price}"

    def save(self, *args, **kwargs):
        # Calculate the total amount for the item
        self.total_amount = self.quantity * self.unit_price
        super().save(*args, **kwargs)
