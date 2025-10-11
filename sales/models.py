from django.db import models
import uuid
from django.utils.translation import gettext_lazy as _
from django.utils.timezone import now
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.core.validators import MinValueValidator
from django.contrib.auth import get_user_model
from commanddesk.models import Business
User = get_user_model()


class DocumentDownload(models.Model):
    """
    Model for tracking document downloads.
    """
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='document_downloads')
    download_date = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="IP Address")
    
    def __str__(self):
        return f"{self.content_object} downloaded by {self.user.username} on {self.download_date}"

    class Meta:
        ordering = ['-download_date']
        verbose_name = 'Document Download'
        verbose_name_plural = 'Document Downloads'


class DocumentItem(models.Model):
    """Model for items in documents (Invoice, Quote, Receipt).
    """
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



class Document(models.Model):
    """
    Stores data for Invoice, Quote or Receipt documents.
    """
    class DocumentType(models.TextChoices):
        INVOICE = "INVOICE", _("Invoice")
        QUOTE = "QUOTE", _("Quote")
        RECEIPT = "RECEIPT", _("Receipt")
        PURCHASE_ORDER = "PURCHASE_ORDER", _("Purchase Order")
        SALES_ORDER = "SALES_ORDER", _("Sales Order")

    class InvoiceStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        READY = "READY", _("Ready")
        PENDING = "PENDING", _("Pending")
        PAID = "PAID", _("Paid")
        OVERDUE = "OVERDUE", _("Overdue")
        PARTIALLY_PAID = "PARTIALLY_PAID", _("Partially Paid")

    class QuoteStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        SENT = "SENT", _("Sent")
        ACCEPTED = "ACCEPTED", _("Accepted")
        READY = "READY", _("Ready")
        EXPIRED = "EXPIRED", _("Expired")
        CANCELLED = "CANCELLED", _("Cancelled")
        CONVERTED = "CONVERTED", _("Converted to Invoice")

    class PurchaseOrderStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        SENT = "SENT", _("Sent")
        ACCEPTED = "ACCEPTED", _("Accepted")

    class SalesOrderStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        SENT = "SENT", _("Sent")
        ACCEPTED = "ACCEPTED", _("Accepted")
        READY = "READY", _("Ready")
        CANCELLED = "CANCELLED", _("Cancelled")


    class ReceiptStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        PAID = "PAID", _("Paid")
        CANCELLED = "CANCELLED", _("Cancelled")

    class Discount(models.Model):
        DISCOUNT_TYPES = [
            ('percentage', 'Percentage'),
            ('fixed', 'Fixed Amount'),
        ]
        discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
        value = models.DecimalField(max_digits=6, decimal_places=2)  # e.g., 10 for 10% or 50 for K50
        
    
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )

    TAX_CALCULATION_CHOICES = (
        ('reverse', 'reverse'),
        ('forward', 'forward'),
    )

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    document_number = models.CharField(max_length=12, unique=True, editable=False)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="documents"
    )
    customer = models.ForeignKey(
        "Customer", on_delete=models.SET_NULL, null=True, related_name="documents"
    )
    document_type = models.CharField(
        max_length=20, choices=DocumentType.choices, default=DocumentType.INVOICE
    )
    description = models.TextField(blank=True, null=True)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    due_date = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=10)
    created_on = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    items = GenericRelation("DocumentItem", related_query_name="document", blank=True, null=True)
    tax_calc_type = models.CharField(max_length=10, choices=TAX_CALCULATION_CHOICES, default='forward')
    tax = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount = models.OneToOneField(Discount, on_delete=models.SET_NULL, null=True, blank=True, related_name='document')
    # add terms and notes fields
    terms = models.TextField(blank=True, null=True, verbose_name="Terms and Conditions")
    notes = models.TextField(blank=True, null=True, verbose_name="Notes")
    prepared_by = models.CharField(blank=True, null=True, max_length=100, verbose_name="Prepared By")

    def __str__(self):
        # return date and time from created at
        return f"{self.document_type}-{self.document_number} - K{self.total_amount}"

    @property
    def total_amount(self):
        """
        Sums up all invoices created by user matching given status
        returns:
        total_amount: Total amount of invoices
        """
        return sum(item.total_amount for item in self.items.all())


    @property
    def is_overdue(self):
        if self.document_type == self.DocumentType.INVOICE:
            return self.due_date and now() > self.due_date and self.status == self.InvoiceStatus.PENDING
        elif self.document_type == self.DocumentType.QUOTE:
            return self.due_date and now() > self.due_date and self.status == self.QuoteStatus.SENT
        return False

    def save(self, *args, **kwargs):
        if not self.document_number:
            last_document = Document.objects.filter(document_type=self.document_type).order_by("id").last()
            new_number = 1 if not last_document else last_document.id + 1
            # prefix the doc number with Q if Quote, I if Invoice, R if Receipt
            if self.document_type == self.DocumentType.INVOICE:
                self.document_number = f"INV-{new_number:06d}"
            elif self.document_type == self.DocumentType.QUOTE:
                self.document_number = f"QUO-{new_number:06d}"
            elif self.document_type == self.DocumentType.RECEIPT:
                self.document_number = f"REC-{new_number:06d}"
            elif self.document_type == self.DocumentType.PURCHASE_ORDER:
                self.document_number = f"PO-{new_number:06d}"
            elif self.document_type == self.DocumentType.SALES_ORDER:
                self.document_number = f"SO-{new_number:06d}"
            else:
                raise ValueError('Unsupported Document type specified')
        
        if self.document_type == self.DocumentType.INVOICE:
            if self.status not in dict(self.InvoiceStatus.choices):
                self.status = self.InvoiceStatus.DRAFT
        elif self.document_type == self.DocumentType.QUOTE:
            if self.status not in dict(self.QuoteStatus.choices):
                self.status = self.QuoteStatus.DRAFT
        elif self.document_type == self.DocumentType.PURCHASE_ORDER:
            if self.status not in dict(self.PurchaseOrderStatus.choices):
                self.status = self.PurchaseOrderStatus.DRAFT
        elif self.document_type == self.DocumentType.SALES_ORDER:
            if self.status not in dict(self.SalesOrderStatus.choices):
                self.status = self.SalesOrderStatus.DRAFT
        elif self.document_type == self.DocumentType.RECEIPT:
            if self.status not in dict(self.ReceiptStatus.choices):
                self.status = self.ReceiptStatus.PENDING

        super().save(*args, **kwargs)


class InvoicePayment(models.Model):
    """
    Model for managing payments made against invoices.
    """
    invoice = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='payments')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(blank=True, null=True)
    payment_method = models.CharField(max_length=50, blank=True, null=True)
    reference_number = models.CharField(max_length=100, blank=True, null=True)
    tax_amount = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    status = models.CharField(
        max_length=10,
        choices=[("pending", "Pending"), ("completed", "Completed"), ("failed", "Failed")],
        default="completed"
    )
    

    def __str__(self):
        return f"Payment of {self.subtotal} for {self.invoice.document_number} on {self.payment_date}"
    
    def save(self, *args, **kwargs):
        """Override save to ensure proper calculations"""
        if int(self.subtotal) <= 0:
            raise ValueError("Payment amount must be greater than zero")
        
        # generate a reference number if not provided
        if not self.reference_number:
            self.reference_number = f"PAY-{self.invoice.document_number}-{self.payment_date.strftime('%Y%m%d%H%M%S')}"
        
        # Ensure the payment does not exceed the invoice total
        if int(self.subtotal) > int(self.invoice.total_amount):
            raise ValueError("Payment amount cannot exceed invoice total amount")

        # Ensure additional payments on same invoice does not exceed the invoive total
        total_payments = sum(payment.subtotal for payment in self.invoice.payments.all())
        if int(total_payments) + int(self.subtotal) > int(self.invoice.total_amount):
            raise ValueError("Total payments cannot exceed invoice total amount")
        
        super().save(*args, **kwargs)

    
    @property
    def is_partial_payment(self):
        """Check if this payment is a partial payment"""
        return self.invoice.total_amount > self.subtotal
        
    @property
    def is_full_payment(self):
        """Check if this payment covers the full invoice amount"""
        return self.invoice.total_amount <= self.subtotal
    
    @property
    def remaining_balance(self):
        """Calculate the remaining balance on the invoice after this payment"""
        total_payments = sum(payment.subtotal for payment in self.invoice.payments.all())
        return self.invoice.total_amount - total_payments

    @staticmethod
    def get_monthly_revenue_for_period(user, start_date, end_date):
        """Calculate total revenue from invoice payments within a specific period.
        Args:
            user (User): The user whose payments to consider.
            start_date (datetime): Start date of the period.
            end_date (datetime): End date of the period.
        Returns:
            Decimal: Total revenue for the specified period.
        """
        return InvoicePayment.objects.filter(
            payment_date__range=(start_date, end_date),
            invoice__created_by=user
        ).aggregate(total_revenue=models.Sum('subtotal'))['total_revenue'] or 0
        
    @staticmethod
    def get_yearly_revenue_for_period(user, start_date, end_date):
        """Calculate total revenue from invoice payments within a specific period."""
        return InvoicePayment.objects.filter(
            payment_date__range=(start_date, end_date),
            invoice__created_by=user
        ).aggregate(total_revenue=models.Sum('subtotal'))['total_revenue'] or 0

    @staticmethod
    def get_total_payments_for_invoice(invoice):
        """Get total payments made for a specific invoice."""
        return InvoicePayment.objects.filter(invoice=invoice).aggregate(total_payments=models.Sum('subtotal'))['total_payments'] or 0

    @staticmethod
    def get_payments_by_method(method):
        """Get all payments made using a specific method."""
        return InvoicePayment.objects.filter(payment_method=method).order_by('-payment_date')

    class Meta:
        ordering = ['-payment_date']
        verbose_name = 'Invoice Payment'
        verbose_name_plural = 'Invoice Payments'



class Customer(models.Model):
    """
    Model for Customer with basic information.
    """
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='customers')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=10, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    created_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                   null=True, related_name='customers_added')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                   null=True, related_name='customers_updates')


    def __str__(self):
        return f"{self.first_name} {self.last_name}"
