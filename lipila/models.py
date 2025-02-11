from django.contrib.auth.models import User
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.conf import settings
from decimal import Decimal
from CommandDesk.globals import PROVINCES
from CommandDesk.models import BusinessEntity



class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('food', 'Food'),
        ('transport', 'Transport'),
        ('entertainment', 'Entertainment'),
        ('bills', 'Bills'),
        ('health', 'Health'),
        ('education', 'Education'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)  # Link to the user
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)  # Expense category
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # Expense amount
    date = models.DateField()  # Date of the expense
    description = models.TextField(blank=True, null=True)  # Optional description of the expense

    def __str__(self):
        return f"{self.user.username} - {self.category} - K{self.amount} on {self.date}"

    class Meta:
        ordering = ['-date']  # Sort by most recent expense first


class Budget(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    month = models.DateField()  # Store the month and year
    total_budget = models.DecimalField(max_digits=10, decimal_places=2)  # Budget amount

    def __str__(self):
        return f"{self.user.username} - {self.month.strftime('%B %Y')}: K {self.total_budget}"


class PayLaterFee(models.Model):
    fixed_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    percentage_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    created_at =  models.DateTimeField(auto_now=True)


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
    is_active = models.BooleanField(default=True)
    is_premium = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    mobile_money_number = models.CharField(max_length=15, blank=True, null=True)
    mobile_money_account_name = models.CharField(max_length=100, blank=True, null=True)
    logo = models.ImageField(upload_to='business_logos/', blank=True, null=True)
    nickname = models.CharField(max_length=100, blank=True, null=True)
        
    
    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = Businesse.objects.generate_unique_id()
        super().save(*args, **kwargs)


class Product(models.Model):
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    stock = models.PositiveIntegerField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    
    def save(self, *args, **kwargs):
        if not self.business:
            raise ValueError("Product must belong to a business")
        super().save(*args, **kwargs)


class Discount(models.Model):
    DISCOUNT_TYPES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='discounts')
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
    value = models.DecimalField(max_digits=6, decimal_places=2)  # e.g., 10 for 10% or 50 for K50
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    max_purchases = models.PositiveIntegerField(null=True, blank=True)  # e.g., 10 products
    active_days = models.CharField(
        max_length=100, 
        null=True, 
        blank=True, 
        help_text="Comma-separated days e.g. Monday,Tuesday"
    )
    usage_count = models.PositiveIntegerField(default=0)

    def is_active(self):
        """
        Check if the discount is currently valid.
        """
        now = timezone.now()
        if self.start_time <= now and (not self.end_time or now <= self.end_time):
            if self.active_days:
                days = [day.strip().lower() for day in self.active_days.split(',')]
                if now.strftime("%A").lower() not in days:
                    return False
            if self.max_purchases and self.usage_count >= self.max_purchases:
                return False
            return True
        return False

    def __str__(self):
        return f"{self.product.name} - {self.discount_type} ({self.value})"


class PosTransaction(models.Model):
    receipt_number = models.CharField(max_length=100, blank=True, null=True, unique=True)
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    item = models.JSONField()
    cost = models.DecimalField(max_digits=10, decimal_places=2)
    cash = models.DecimalField(max_digits=10, decimal_places=2)
    change = models.DecimalField(max_digits=10, decimal_places=2)
    processing_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(
        max_length=20,
        choices=[('PENDING', 'Pending'), ('PAID', 'Paid'), ('CANCELLED', 'Cancelled')],
        default='PENDING'
    )
    
    def save(self, *args, **kwargs):
        if not self.business:
            raise ValueError("Transaction must belong to a business")
        if not self.receipt_number:
            self.receipt_number = self.generate_receipt_number()
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.business.name} - {self.cost} {self.created_at}"
    
    class Meta:
        ordering = ["-created_at"]

    # Generate sequential receipt number
    @staticmethod
    def generate_receipt_number():
        last_transaction = PosTransaction.objects.order_by('-id').first()
        if last_transaction and last_transaction.receipt_number.isdigit():
            return str(int(last_transaction.receipt_number) + 1).zfill(6)  # Zero-pad to maintain uniform length
        return "000001"  # Start with 000001 if no transactions exist


    def clean(self):
        if self.item:
            for i in self.item:
                if not all(k in i for k in ("name", "quantity", "itemTotal", "cost", "cash", "change", "price")):
                    raise ValidationError("Each item must include 'name', 'quantity', and 'price'.")


class LipilaPromotionDiscount(models.Model):
    """
    Stores discount information for customers. Provided by lipila
    """
    DISCOUNT_TYPES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    business = models.OneToOneField(Businesse, on_delete=models.CASCADE, related_name='discounts')
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
    value = models.DecimalField(max_digits=6, decimal_places=2, default=0)  # e.g., 10 for 10% or 50 for K50
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    max_purchases = models.PositiveIntegerField(default=10)  # e.g., 10 purchases
    min_purchase_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_purchase_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    active_days = models.CharField(
        max_length=100, 
        null=True, 
        blank=True, 
        help_text="Comma-separated days e.g. Monday,Tuesday"
    )
    usage_count = models.PositiveIntegerField(default=0)

    def is_active(self):
        """
        Check if the discount is currently valid.
        """
        now = timezone.now()
        if self.start_time <= now and (not self.end_time or now <= self.end_time):
            if self.active_days:
                days = [day.strip().lower() for day in self.active_days.split(',')]
                if now.strftime("%A").lower() not in days:
                    return False
            if self.max_purchases and self.usage_count >= self.max_purchases:
                return False
            return True
        return False

    def __str__(self):
        return f"{self.business.name} - {self.discount_type} ({self.value})"


class BusinessPayLaterSetting(models.Model):
    business = models.OneToOneField(Businesse, on_delete=models.CASCADE, related_name="pay_later_settings")
    max_credit_limit = models.DecimalField(max_digits=10, decimal_places=2)  # Total credit available for the business
    max_purchases = models.PositiveIntegerField(null=True, blank=True)  # Optional limit on total pay later purchases
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    used_credit = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Total credit used by the business
    

    @property
    def available_credit(self):
        """
        Calculate and return the available credit for the business.
        """
        return max(Decimal("0.00"), self.max_credit_limit - self.used_credit)

    @available_credit.setter
    def available_credit(self, value):
        """
        Set the available credit for the user by adjusting the used credit.
        """
        if value > self.max_credit_limit:
            raise ValueError("Available credit cannot exceed the credit limit.")
        self.used_credit = self.max_credit_limit - value
        

class UserPayLaterAccount(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pay_later_account")
    credit_limit = models.DecimalField(max_digits=10, decimal_places=2)  # Maximum amount the user can borrow
    outstanding_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)  # Current unpaid amount
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    used_credit = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Total credit used by the user
    
    @property
    def available_credit(self):
        """
        Calculate and return the available credit for the user.
        """
        return max(Decimal("0.00"), self.credit_limit - self.used_credit)

    @available_credit.setter
    def available_credit(self, value):
        """
        Set the available credit for the user by adjusting the used credit.
        """
        if value > self.credit_limit:
            raise ValueError("Available credit cannot exceed the credit limit.")
        self.used_credit = self.credit_limit - value

    
class UserDiscount(models.Model):
    DISCOUNT_TYPES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='discounts')
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
    value = models.DecimalField(max_digits=6, decimal_places=2, default=0)  # e.g., 10 for 10% or 50 for K50
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    max_purchases = models.PositiveIntegerField(null=True, blank=True)  # e.g., 10 products
    active_days = models.CharField(
        max_length=100, 
        null=True, 
        blank=True, 
        help_text="Comma-separated days e.g. Monday,Tuesday"
    )
    usage_count = models.PositiveIntegerField(default=0)

    def is_active(self):
        """
        Check if the discount is currently valid.
        """
        now = timezone.now()
        if self.start_time <= now and (not self.end_time or now <= self.end_time):
            if self.active_days:
                days = [day.strip().lower() for day in self.active_days.split(',')]
                if now.strftime("%A").lower() not in days:
                    return False
            if self.max_purchases and self.usage_count >= self.max_purchases:
                return False
            return True
        return False

    def __str__(self):
        return f"{self.product.name} - {self.discount_type} ({self.value})"


class PayLaterTransaction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pay_later_transactions")
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name="pay_later_transactions")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    processing_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=100, editable=False)
    status = models.CharField(
        max_length=20,
        choices=[('PENDING', 'Pending'), ('PAID', 'Paid'), ('CANCELLED', 'Cancelled')],
        default='PENDING'
    )


class KYCData(models.Model):
    ID_TYPES = [
        ('NRC', 'National Registration Card'),
        ('Passport', 'Passport'),
        ('Driver', 'Driver\'s License'),
    ]
       
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='kyc_data')
    id_document = models.FileField(upload_to='kyc_documents/', blank=True, null=True)
    id_type = models.CharField(max_length=20, choices=ID_TYPES, null=True, blank=True)
    id_number = models.CharField(max_length=20, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    district = models.CharField(max_length=100, null=True, blank=True)
    province = models.CharField(max_length=100, choices=PROVINCES, blank=True, null=True)
    primary_mobile = models.CharField(max_length=15, null=True, blank=True)
    secondary_mobile = models.CharField(max_length=15, blank=True, null=True)
    digital_photo = models.ImageField(upload_to='kyc_photos/', blank=True, null=True)
    place_of_work = models.CharField(max_length=255, null=True, blank=True)
    monthly_salary = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    mobile_money_number = models.CharField(max_length=15, blank=True, null=True)
    mobile_money_account_name = models.CharField(max_length=100, blank=True, null=True)
    Pay_later_enabled = models.BooleanField(default=False)
    discount_enabled = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        # Define the fields required for verification
        required_fields = [
            self.id_document,
            self.id_number,
            self.primary_mobile,
            self.address,
            self.district,
            self.mobile_money_number,
            self.mobile_money_account_name,
        ]
        # Check if all required fields are set
        if all(required_fields):
            self.is_verified = True
        else:
            self.is_verified = False

        # Call the original save method
        super().save(*args, **kwargs)

    def __str__(self):
        return f"KYC Data for {self.user.username}"


class Customer(models.Model):

    business = models.OneToOneField(Businesse, on_delete=models.CASCADE, related_name='customers')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=10)
    address = models.TextField()
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
