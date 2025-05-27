from django.http import JsonResponse
from commanddesk.decorators import custom_login_required
from django.core.paginator import Paginator
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from django.urls import reverse
from django.db.models import Q
from django.utils import timezone
from commanddesk.utils import total_costs_for_business, recent_activities
from commanddesk.decorators import custom_login_required
from commanddesk.models import Transaction, Document, Businesse
from lipila.utils import total_payments, get_user_business

now = timezone.localtime(timezone.now())

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


def index(request):
    return render(request, "lipila/index.html")


@custom_login_required
def main_dashboard_view(request):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    # manage staff users, redirect to admin dashboard
    if request.user.is_staff:
        return redirect(reverse("admin_dashboard"))
    business = get_user_business(request.user)
    if business:
        if not business.is_active:
            messages.warning(request, 
                f"Your business account {business.name} is \
                currently unverified. Please check your Email or Contact us to verify.")
        request.session["business_name"] = business.name
        request.session["unique_id"] = business.unique_id
        request.session["business_category"] = business.category
        request.session['is_active'] = business.is_active
        request.session['is_verified'] = business.is_verified
        request.session['is_premium'] = business.is_premium
    else:
        return redirect(
            reverse("lipila:consumer_dashboard", kwargs={"user": request.user})
        )

    # Get transactions (Collections, Withdrawals)
    transactions_list = Transaction.objects.filter(
        Q(owner=request.user)
        & Q(status__in=["successful", "pending"])
        & ~Q(transaction_type="disbursement")
    ).order_by("-created_on")
    pending_withdrawals = Transaction.objects.filter(
        Q(owner=request.user) & Q(status="pending") & Q(transaction_type="withdrawal")
    ).order_by("-created_on")
    paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)

    # Calculate balance dynamically
    total_collections = Transaction.get_total_collections(request.user)
    available_balance = Transaction.get_available_balance(request.user)
    # get time from 01 to 23 hrs
    start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_time = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    total_collected_today = Transaction.get_total_collections_for_period(
        request.user, start_time, end_time
    )
    # Sum all invoice pending amounts total
    invoices = Document.objects.filter(
        created_by=request.user, status="PENDING"
    ).order_by("-created_on")

    pending_collections = 0
    for invoice in invoices:
        pending_collections += invoice.total_amount

    # Payment URL
    payment_url = request.build_absolute_uri(
        f"https://lbs.lipila.tech/lbs/payments/{business.unique_id}/?send-to={business.name}"
    )

    # Get recent activities
    recent_activity = recent_activities(request.user)
    # Convert total costs from Decimal to float for readability
    costs = [round(float(cost), 2) for cost in total_costs_for_business(request.user)]
    # aggregate costs
    # add early withdraw cost k7 if withdraw_balance <=500 else K12
    early_withdraw_cost = 5 if available_balance <= 500 else 12

    costs.append(float(early_withdraw_cost))   # add early withdraw cost to costs
    total_costs = sum(costs)  # sum all costs
    withdraw_balance = float(available_balance) - total_costs,

    customer_discount = 0
    min_purchase_amount = 0
    max_purchase_amount = 0
    discount_value = 0
    if business.discounts.is_active():
        # Set Discounts (if active)
        discount_value = business.discounts.value
        if business.discounts.discount_type == "percentage":
            customer_discount = business.discounts.value / 100
        else:
            customer_discount = (
                business.discounts.value / business.discounts.max_purchases
            )
        min_purchase_amount = business.discounts.min_purchase_amount
        max_purchase_amount = business.discounts.max_purchase_amount

    context = {
        "transactions": transactions,
        "tpin": business.tax_id_number,
        "total_collected": total_collections,
        "total_collected_today": total_collected_today,
        "recent_activity": recent_activity,
        "available_balance": float(available_balance),
        "withdraw_balance": withdraw_balance[0],
        "early_withdraw_cost": early_withdraw_cost,
        "pending_withdrawals": pending_withdrawals,
        "costs": costs,
        "total_costs": total_costs,
        "unique_id": business.unique_id,
        "business_category": business.category,
        "payment_link": payment_url,
        "discount_value": discount_value,
        "pending_collections": pending_collections,
        "customer_discount": customer_discount,
        "min_purchase_amount": min_purchase_amount,
        "max_purchase_amount": max_purchase_amount,
        "discount_type": business.discounts.discount_type,
        "business": business,
    }

    return render(request, "lipila/admin/dashboard.html", context)


def consumer_dashboard_view(request, user):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    user = User.objects.get(username=user)
    try:
        if user.investor_profile:
            return redirect(reverse("investment:investor_dashboard"))
    except Exception:
        pass
    business = get_user_business(request.user)

    if business:
        return redirect(reverse("lipila:dashboard"))
    payments_list = Transaction.objects.filter(payer=user).order_by("-created_on")
    paginator = Paginator(payments_list, 10)  # 10 transactions per page
    page_number = request.GET.get("page")
    payments = paginator.get_page(page_number)
    try:
        credit_limit = user.pay_later_account.credit_limit
        available_credit = user.pay_later_account.available_credit
        outstanding_balance = user.pay_later_account.outstanding_balance

    except User.pay_later_account.RelatedObjectDoesNotExist:
        credit_limit = 0
        available_credit = 0
        outstanding_balance = 0
        
    context = {
        "payments": payments,
        "pay_later_limit": credit_limit,
        "available_credit": available_credit,
        "outstanding_balance": outstanding_balance,
        "total_payments": total_payments(user),
    }
    return render(request, "lipila/regular/dashboard.html", context)

@custom_login_required
def help_view(request):
    return render(request, "lipila/info/help.html")


def terms_view(request):
    return render(request, "lipila/info/terms.html")


def privacy_policy_view(request):
    return render(request, "lipila/info/privacy.html")

def cookie_policy_view(request):
    return render(request, "lipila/info/cookies.html")


def about_services_view(request):
    return render(request, "lipila/info/services.html")


