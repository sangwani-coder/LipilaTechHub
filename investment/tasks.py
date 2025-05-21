from celery import shared_task
from datetime import timedelta
from investment.models import Investment, Payout

@shared_task
def process_biweekly_payouts():
    # Get all active investments
    active_investments = Investment.objects.filter(is_active=True)
    
    for investment in active_investments:
        # Calculate payout amount
        payout_amount = investment.calculate_regular_payout()
        
        # Determine period dates (last payout or purchase date)
        last_payout = investment.payouts.order_by('-period_end').first()
        period_start = last_payout.period_end if last_payout else investment.purchase_date
        period_end = period_start + timedelta(days=14)
        
        # Create new payout
        Payout.objects.create(
            investment=investment,
            amount=payout_amount,
            period_start=period_start,
            period_end=period_end,
            payment_method=investment.investor.preferred_payment_method,
            notes=f"Bi-weekly payout for {period_start} to {period_end}"
        )
        
        # Update investor balance
        investor = investment.investor
        investor.balance += payout_amount
        investor.save()