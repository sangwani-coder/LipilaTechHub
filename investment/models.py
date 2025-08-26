from django.db import models
from decimal import Decimal
from commanddesk.models import Businesse
from django.contrib.auth import get_user_model
User = get_user_model()

class StockItem(models.Model):
    """Represents a type of beer stock that can be invested in"""
    name = models.CharField(max_length=100)
    supplier = models.CharField(max_length=100)
    cost_price = models.DecimalField(max_digits=8, decimal_places=2, help_text="Cost per stock to the bar")
    selling_price = models.DecimalField(max_digits=8, decimal_places=2, help_text="Price per stock to customers")
    quantity_in_stock = models.PositiveIntegerField(default=0)
    profit_percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        default=Decimal('10.00'),
        help_text="Percentage of profit shared with investors"
    )
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} (K{self.cost_price})"
    
    def calculate_profit_margin(self):
        """Calculate profit margin percentage"""
        if self.selling_price == 0 or self.cost_price == 0:
            return 0
        profit = self.selling_price - self.cost_price
        return round((profit / self.cost_price) * 100, 2)

    @property
    def stock_status(self):
        """Get stock status as text"""
        if self.quantity_in_stock == 0:
            return 'out_of_stock'
        elif self.quantity_in_stock < 5:
            return 'low_stock'
        return 'in_stock'
        
    # Add to StockItem model
    def calculate_profit_per_stock(self):
        """Calculate profit per single stock"""
        return self.selling_price - self.cost_price

    def calculate_investor_share(self):
        """Calculate how much investor gets per stock"""
        return (self.calculate_profit_per_stock() * self.profit_percentage) / 100


class Investor(models.Model):
    """Represents someone who invests in beer stocks"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='investor_profile')
    business = models.ForeignKey(Businesse, on_delete=models.CASCADE, related_name='investors')
    phone = models.CharField(max_length=20)
    preferred_payment_method = models.CharField(
        max_length=20,
        choices=[
            ('CASH', 'Cash'),
            ('CREDIT', 'Bar Credit'),
            ('REINVEST', 'Reinvest')
        ],
        default='CASH'
    )
    date_joined = models.DateTimeField(auto_now_add=True)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    def __str__(self):
        return f"{self.user.get_full_name()}" if self.user.last_name else self.user.username
    
    def total_invested(self):
        """Calculate total amount currently invested"""
        active_investments = self.investments.filter(is_active=True)
        return sum(inv.total_investment for inv in active_investments)

    def total_earned(self):
        """Calculate total earnings from all investments"""
        return sum(inv.calculate_current_value() for inv in self.investments.all())

class Investment(models.Model):
    """Tracks each stock purchased by an investor"""
    investor = models.ForeignKey(Investor, on_delete=models.CASCADE, related_name='investments')
    stock = models.ForeignKey(StockItem, on_delete=models.PROTECT)
    purchase_date = models.DateTimeField(auto_now_add=True)
    purchase_price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    closed_date = models.DateTimeField(null=True, blank=True)
    
    def calculate_remaining_value(self):
        """Calculate any remaining value when closing the investment"""
        if not self.is_active:
            return Decimal('0.00')
            
        # Example calculation - adjust based on your business logic
        total_invested = self.total_investment
        total_payouts = self.payouts.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        # Simple implementation - return 80% of remaining value
        remaining_value = (total_invested - total_payouts) * Decimal('0.8')
        return max(remaining_value, Decimal('0.00'))
    
    def __str__(self):
        return f"{self.investor} - {self.stock} x{self.quantity}"
    
    @property
    def total_investment(self):
        return self.purchase_price * self.quantity
    
    @property
    def last_payout_date(self):
        last_payout = self.payouts.order_by('-period_end').first()
        return last_payout.period_end if last_payout else None
        
    def calculate_current_value(self):
        # Sum of all payouts plus any remaining value
        total_payouts = self.payouts.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        
        if self.is_active:
            # Add logic to calculate remaining value if needed
            pass
        return total_payouts

    def calculate_roi(self):
        invested = self.total_investment
        current = self.calculate_current_value()
        return round(((current - invested) / invested) * 100, 2)
    
    def calculate_initial_payout(self):
        """Calculate the first payout amount"""
        # Example: 10% of projected 2-week profit
        profit_per_stock = self.stock.selling_price - self.stock.cost_price
        return (profit_per_stock * Decimal('0.10')) * self.quantity
    
    def calculate_regular_payout(self):
        """Calculate regular bi-weekly payout"""
        base_amount = self.stock.selling_price * Decimal('0.15') * self.quantity
        return base_amount

class Payout(models.Model):
    """Records each payout to investors"""
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='payouts')
    period_start = models.DateField()
    period_end = models.DateField()
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=Investor._meta.get_field('preferred_payment_method').choices)
    payment_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"Payout K{self.amount} to {self.investment.investor}"

class StockMovement(models.Model):
    """Tracks inventory changes"""
    stock = models.ForeignKey(StockItem, on_delete=models.CASCADE)
    quantity = models.IntegerField(help_text="Positive for additions, negative for sales")
    movement_type = models.CharField(
        max_length=20,
        choices=[
            ('PURCHASE', 'Supplier Purchase'),
            ('SALE', 'Customer Sale'),
            ('ADJUSTMENT', 'Inventory Adjustment'),
            ('INVESTMENT', 'Investor Purchase')
        ]
    )
    reference = models.CharField(max_length=100, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    def __str__(self):
        return f"{self.movement_type} - {self.stock} x{abs(self.quantity)}"


class ProfitCalculation(models.Model):
    """Stores periodic profit calculations"""
    period_start = models.DateField()
    period_end = models.DateField()
    total_revenue = models.DecimalField(max_digits=10, decimal_places=2)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2)
    total_profit = models.DecimalField(max_digits=10, decimal_places=2)
    investor_share = models.DecimalField(max_digits=10, decimal_places=2)
    calculated_at = models.DateTimeField(auto_now_add=True)
    is_locked = models.BooleanField(default=False, help_text="Prevent further modifications")
    
    def __str__(self):
        return f"Profit Calc {self.period_start} to {self.period_end}"

class InvestmentWithdrawal(models.Model):
    """Tracks when investors withdraw funds"""
    investor = models.ForeignKey(Investor, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    withdrawal_date = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)
    
    def __str__(self):
        return f"Withdrawal K{self.amount} by {self.investor}"