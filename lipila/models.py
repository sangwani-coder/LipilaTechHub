from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.conf import settings
from commanddesk.globals import PROVINCES
from commanddesk.models import Business
from django.contrib.auth import get_user_model
User = get_user_model()


class ZpayUser(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, related_name="zpay_user")
    login_id = models.CharField(max_length=100, unique=True)
    password = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.user.username} - K{self.login_id}"


class Collection(models.Model):
    TRANSACTION_STATUS = (
    ('pending', 'pending'),
    ('successful', 'successful'),
    ('failed', 'failed'),
    ('UNKNOWN', 'UNKNOWN'),
    )

    WALLET_TYPE = (
        ('airtel', 'Airtel'),
        ('mtn', 'MTN')
    )
    business = models.ForeignKey(ZpayUser, on_delete=models.CASCADE, related_name='collections')
    wallet_type = models.CharField(
        max_length=10, choices=WALLET_TYPE) # airtel  or mtn, in future visa etc
    payer = models.CharField(max_length=15)  # payer Mobile number in MSISDN format
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=50, null=True, blank=True)
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(
        max_length=10, choices=TRANSACTION_STATUS, default='pending')
    created_on = models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return f"{self.user.user.username} - K{self.amount} from {self.payer} on {self.created_on.strftime('%Y-%m-%d %H:%M')}"

class Withdrawal(models.Model):
    WITHDRAWAL_TYPES = (
        ('bank', 'Bank Transfer'),
        ('mobile_money', 'Mobile Money'),
    )
    WITHDRAW_INITIATOR = (
        ('user', 'User'),
        ('admin', 'Admin'),
    )
    drawer = models.ForeignKey(Business, on_delete=models.SET_NULL, related_name='withdrawals', null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=50, null=True, blank=True)
    transaction_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(
        max_length=10, choices=Collection.TRANSACTION_STATUS, default='pending')
    created_on = models.DateTimeField(auto_now_add=True)
    withdrawal_type = models.CharField(max_length=20, choices=WITHDRAWAL_TYPES, default='mobile_money')
    initiated_by = models.CharField(max_length=10, choices=WITHDRAW_INITIATOR, default='user')
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_withdrawals')
    withdrawal_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    note = models.TextField(null=True, blank=True)

    def save(self):
        """Ensure withdrawal charge is calculated before saving.
        Ensure withdrawal amount does not exceed available balance.
        """
        if self.drawer:
            wallet_balance = self.drawer.wallet_balance
            if self.amount > wallet_balance:
                raise ValidationError("Withdrawal amount exceeds available wallet balance.")
            # Example: 2% withdrawal charge
            self.withdrawal_charge = (self.amount * Decimal("0.02")).quantize(Decimal("0.01"))
        super().save()

    def __str__(self):
        return f"{self.user.user.username} - K{self.amount} withdrawal on {self.created_on.strftime('%Y-%m-%d %H:%M')}"

class Disbursement(models.Model):
    # Disbursement fields go here
    pass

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
        return f"{self.user.username} - {self.month.strftime('%B %Y')}: K {self.total_budget}" if self.month else f"{self.user.username} - No Month Specified: K {self.total_budget}"


class PayLaterFee(models.Model):
    """
    Stores paylater data
    """
    fixed_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    percentage_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    created_on =  models.DateTimeField(auto_now=True)

    def get_fee(self):
        """
        Calculate the total fee based on the fixed amount and percentage amount.
        :param amount: The base amount to calculate the percentage fee.
        :return: The total fee as a Decimal.
        """
        return self.fixed_amount


class Product(models.Model):
    """
    Represents a product that can be sold by a business.
    """
    # Define the currency choices
    CURRENCY = (
        ("USD", "USD"),
        ("ZMW", "ZMW"),
        ("ZAR", "ZAR"),
    )
    # Define the fields for the Product model
    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY, default="ZMW")
    description = models.TextField(blank=True, null=True)
    created_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                   null=True, related_name='products_added')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                   null=True, related_name='product_updates')

        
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
    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    created_on = models.DateTimeField(auto_now_add=True)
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
        return f"{self.business.name} - {self.cost} {self.created_on}"
    
    class Meta:
        ordering = ["-created_on"]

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
    business = models.OneToOneField(Business, on_delete=models.CASCADE, related_name='discounts')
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
        try:
            if self.start_time <= now and (not self.end_time or now <= self.end_time):
                if self.active_days:
                    days = [day.strip("()' ").lower() for day in self.active_days.split(',')]
                    if now.strftime("%A").lower() not in days:
                        return False
                if self.max_purchases and self.usage_count >= self.max_purchases:
                    return False
                return True
            return False
        except TypeError:
            return False
        
    def update_usage_count(self):
        """
        Update the usage count of the discount.
        """
        self.usage_count += 1
        self.save()


    def __str__(self):
        return f"{self.business.name} - {self.discount_type} ({self.value})"


class BusinessPayLaterSetting(models.Model):
    business = models.OneToOneField(Business, on_delete=models.CASCADE, related_name="pay_later_settings")
    max_credit_limit = models.DecimalField(max_digits=10, decimal_places=2)  # Total credit available for the business
    max_purchases = models.PositiveIntegerField(null=True, blank=True)  # Optional limit on total pay later purchases
    created_on = models.DateTimeField(auto_now_add=True)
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
    created_on = models.DateTimeField(auto_now_add=True)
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
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="pay_later_transactions")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    processing_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_on = models.DateTimeField(auto_now_add=True)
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
    pay_later_enabled = models.BooleanField(default=False)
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

