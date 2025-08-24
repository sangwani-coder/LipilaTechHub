from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils import timezone
from django.core.paginator import Paginator
from commanddesk.models import Transaction, Document
from lipila.utils import total_payments, get_business_profile
now = timezone.localtime(timezone.now())

User = get_user_model()

def index(request):
    context = {
        "show_feature":True,"year":2025
    }
    return render(request, 'patron/index.html', context)

def dashboard(request, user):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    user = User.objects.get(username=user)
    try:
        if user.investor_profile:
            return redirect(reverse("investment:investor_dashboard"))
    except Exception:
        pass
    business = get_business_profile(request.user)

    if business:
        return redirect(reverse("lbs:dashboard"))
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
    return render(request, "patron/dashboard.html", context)