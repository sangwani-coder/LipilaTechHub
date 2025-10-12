
import random
from datetime import datetime
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from .globals import MOBILE_MONEY_PROVIDERS
from zambia_geo.utils import get_province_choices, get_city_choices
from django.contrib.auth import get_user_model
User = get_user_model()


class BaseEntityManager(models.Manager):
    """Custom manager for generating unique IDs for entities.
    """
    def generate_unique_id(self):
        """
        Generates a unique ID for the entity.
        This method ensures that the generated ID is unique across all instances of the model.
        """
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
    name = models.CharField(max_length=255, verbose_name='Legal Business Name')
    # Province field
    province = models.CharField(
        max_length=50,
        choices=get_province_choices(),
        blank=True,
        null=True
    )
    
    # City field that depends on province
    district = models.CharField(
        max_length=50,
        choices=get_city_choices(),
        blank=True,
        null=True
    )
    address = models.TextField(verbose_name="Physical Address 1")
    address_2 = models.TextField(null=True, blank=True, verbose_name="Physical Address 2")
    primary_phone = models.CharField(max_length=20)
    secondary_phone = models.CharField(max_length=20, null=True, blank=True)
    email_address = models.EmailField()
    website = models.URLField(blank=True, null=True)
    admin = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="%(class)s_entities",
        verbose_name="Administrator",
    )
    created_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        """
        Meta class for defining model-level options.
        Attributes:
            abstract (bool): Indicates whether the model is abstract. If set to True, 
                             this model will not be used to create any database table. 
                             Instead, it is meant to be used as a base class for other models.
        """
        abstract = True

    def __str__(self):
        return f"{self.name} - {self.unique_id}"


class Business(BusinessEntity):
    """
    Model to staore business information
    """
    BUSINESS_CATEGORY = (
    ("retail", "Retail"),
    ("food_beverage", "Food & Beverage"),
    ("professional_services", "Professional Services"),
    ("health_wellness", "Health & Wellness"),
    ("education", "Education"),
    ("technology", "Technology"),
    ("finance_insurance", "Finance & Insurance"),
    ("manufacturing", "Manufacturing"),
    ("construction", "Construction"),
    ("real_estate", "Real Estate"),
    ("hospitality", "Hospitality"),
    ("entertainment", "Entertainment"),
    ("arts_culture", "Arts & Culture"),
    ("nonprofit", "Non-Profit"),
    ("transportation", "Transportation"),
    ("agriculture", "Agriculture"),
    ("energy_utilities", "Energy & Utilities"),
    ("telecommunications", "Telecommunications"),
    ("ecommerce", "E-Commerce"),
    ("consulting", "Consulting"),
    ("marketing_advertising", "Marketing & Advertising"),
    ("legal", "Legal Services"),
    ("automotive", "Automotive"),
    ("beauty_personal_care", "Beauty & Personal Care"),
    ("home_improvement", "Home Improvement"),
    ("sports_recreation", "Sports & Recreation"),
    ("publishing_media", "Publishing & Media"),
    ("logistics", "Logistics & Supply Chain"),
    ("environmental", "Environmental Services"),
    ("government", "Government"),
    ("other", "Other"),
    )
    logo = models.ImageField(upload_to='business_logos/', blank=True, null=True)
    nickname = models.CharField(max_length=100, blank=True, null=True)
    tag_line = models.CharField(max_length=100, blank=True, null=True)
    category = models.CharField(max_length=55, choices=BUSINESS_CATEGORY)
    # Legal identification fields
    tax_id_number = models.CharField(max_length=100, blank=True, null=True)
    pacra_registration_number = models.CharField(max_length=100, blank=True, null=True)
    # Bank information
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    bank_account_number = models.CharField(max_length=100, blank=True, null=True)
    bank_branch = models.CharField(max_length=100, blank=True, null=True)
    bank_account_name = models.CharField(max_length=100, blank=True, null=True)
    # Mobile money account
    mobile_money_provider = models.CharField(max_length=15, choices=MOBILE_MONEY_PROVIDERS, blank=True, null=True)
    mobile_money_number = models.CharField(max_length=15, blank=True, null=True)
    mobile_money_account_name = models.CharField(max_length=100, blank=True, null=True)
    # Account control fields
    is_active = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    is_premium = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Business'
        verbose_name_plural = 'Businesses'

    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = Business.objects.generate_unique_id()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name}"


class Promotion(models.Model):
    """
    Model for managing promotions and discounts.
    """
    PROMO_TYPES = (
        ('fixed', 'Fixed Amount'),
        ('percentage', 'Percentage'),
    )
    
    DAY_CHOICES = (
        ('mon', 'Monday'),
        ('tue', 'Tuesday'),
        ('wed', 'Wednesday'),
        ('thu', 'Thursday'),
        ('fri', 'Friday'),
        ('sat', 'Saturday'),
        ('sun', 'Sunday'),
        ('all', 'All Days'),
    )
    
    name = models.CharField(max_length=100)
    description = models.TextField()
    promo_type = models.CharField(max_length=10, choices=PROMO_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    percentage = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        null=True, blank=True
    )
    
    # Eligibility criteria
    all_businesses = models.BooleanField(default=False)
    eligible_businesses = models.ManyToManyField('Business', blank=True)
    min_transaction_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Minimum transaction amount to qualify"
    )
    
    # Timing
    start_date = models.DateField()
    end_date = models.DateField()
    valid_days = models.CharField(
        max_length=3, choices=DAY_CHOICES, default='all',
        help_text="Specific day(s) the promotion is valid"
    )
    
    # Usage limits
    max_uses = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Maximum number of times this promo can be used (leave blank for unlimited)"
    )
    current_uses = models.PositiveIntegerField(default=0)
    
    created_on = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.promo_type})"

    def is_active(self):
        """Check if the promotion is currently active.
        """
        today = timezone.now().date()
        return self.start_date <= today <= self.end_date

    def check_day_eligibility(self, date=None):
        """Check if the promotion is valid for a specific day.
        Args:
            date (str): The date to check in 'YYYY-MM-DD' format. If None, uses the current date.
        Returns:
            bool: True if the promotion is valid for the given date, False otherwise.
        """
        if self.valid_days == 'all':
            return True
        
        date_obj = datetime.strptime(date, '%Y-%m-%d') if date else datetime.now()
        return date_obj.strftime('%a').lower() == self.valid_days

    def apply_discount(self, amount):
        """
        Apply the discount to a given amount based on the promotion type.
        Args:
            amount (Decimal): The original amount to apply the discount to.
        Returns:
            Decimal: The amount after applying the discount.
        """
        if self.promo_type == 'fixed':
            return amount - self.amount
        elif self.promo_type == 'percentage':
            return amount * (1 - (self.percentage / 100))
        return amount

    class Meta:
        """
        Meta class for defining model-level options.
        """
        ordering = ['-start_date']


class Testimonial(models.Model):
    """
    Model managing customer testimonial
    """
    name = models.CharField(max_length=100, verbose_name="Your Name")
    email = models.EmailField(verbose_name="Your Email")
    message = models.TextField(verbose_name="Your Testimonial")
    rating = models.PositiveIntegerField(
        choices=[(1, '1 Star'), (2, '2 Stars'), (3, '3 Stars'), (4, '4 Stars'), (5, '5 Stars')],
        verbose_name="Rating"
    )
    created_on = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False, verbose_name="Approved")


    # Optional: Link to an authenticated user (if available)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="testimonials")

    def __str__(self):
        return f"Testimonial by {self.name} ({self.rating} stars)"

    class Meta:
        verbose_name = "Testimonial"
        verbose_name_plural = "Testimonials"

