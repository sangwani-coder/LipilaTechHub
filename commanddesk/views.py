from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from commanddesk.decorators import custom_login_required
from django.db.models import Q
from lipila.utils import get_business_profile
from .models import Testimonial
from sales.models import Document
from .forms import TestimonialForm
now = timezone.localtime(timezone.now())

@custom_login_required
def console(request):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    business = get_business_profile(request.user)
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
        if business.category == 'education':
            return redirect(reverse('skoolbit:dashboard'))
    else:
        # manage staff users, redirect to admin dashboard
        if request.user.is_staff:
            return redirect(reverse("admin_dashboard"))
        return redirect(
            reverse("patron:dashboard")
        )

    # # Get transactions (Collections, Withdrawals)
    # transactions_list = Transaction.objects.filter(
    #     Q(admin=request.user)
    #     & Q(status__in=["successful", "pending"])
    #     & ~Q(transaction_type="disbursement")
    # ).order_by("-created_on")
    # pending_withdrawals = Transaction.objects.filter(
    #     Q(admin=request.user) & Q(status="pending") & Q(transaction_type="withdrawal")
    # ).order_by("-created_on")
    # paginator = Paginator(transactions_list, 10)
    # page_number = request.GET.get("page")
    # transactions = paginator.get_page(page_number)

    # Calculate balance dynamically
    # monthly_revenue = Transaction.get_monthly_revenue(request.user)
    # available_balance = Transaction.get_available_balance(request.user)
    # get time from 01 to 23 hrs
    start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_time = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    # total_collected_today = Transaction.get_monthly_revenue_for_period(
    #     request.user, start_time, end_time
    # )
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
    # recent_activity = 'recent_activities(request.user)'
    # Convert total costs from Decimal to float for readability
    # costs = [round(float(cost), 2) for cost in total_costs_for_business(request.user)]
    # aggregate costs
    # add early withdraw cost k7 if withdraw_balance <=500 else K12
    # early_withdraw_cost = 5 if available_balance <= 500 else 12

    # costs.append(float(early_withdraw_cost))   # add early withdraw cost to costs
    # total_costs = sum(costs)  # sum all costs
    # withdraw_balance = float(available_balance) - total_costs,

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
        # "transactions": transactions,
        "tpin": business.tax_id_number,
        # "total_collected": monthly_revenue,
        # "total_collected_today": total_collected_today,
        # "recent_activity": recent_activity,
        # "available_balance": float(available_balance),
        # "withdraw_balance": withdraw_balance[0],
        # "early_withdraw_cost": early_withdraw_cost,
        # "pending_withdrawals": pending_withdrawals,
        # "costs": costs,
        # "total_costs": total_costs,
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
    return render(request, "console/index.html", context)

@custom_login_required
def staff_dashboard_view(request):
    """
    Renders the admin dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    # Get transactions (Collections, Withdrawals)
    # transactions_list = Transaction.objects.filter(admin=request.user).order_by("-created_on")
    # paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    # transactions = paginator.get_page(page_number)
    context = {
        "transactions": '',
    }
    return render(request, "commanddesk/dashboard.html", context)

def get_started(request):
    context={
        "year": 2025,
    }
    return render(request, 'commanddesk/get_started.html', context)

def index(request):
    """Renders the index page
    """
        
    testimonials = Testimonial.objects.filter(is_approved=True)
    # dictionary of ads
    ads = [
        # {
        #     "ad_header": "Chafwa",
        #     "ad_title": "Manage Donations Seamlessly",
        #     "ad_text": "Simplify donation management with Chafwa. Track, acknowledge, and report donations effortlessly.",
        #     "ad_link": reverse("features") + "#patron"
        # },
        # {
        #     "ad_header": "LBS-Investment",
        #     "ad_title": "Grow Your Wealth with LBS-Investment",
        #     "ad_text": "Manage your investments with ease using LBS-Investment. Track portfolios, analyze performance, and make informed decisions.",
        #     "ad_link": reverse("features") + "#investment"
        # },
        # {
        #     "ad_header": "LBS-HR",
        #     "ad_title": "Streamline HR Processes with LBS-HR",
        #     "ad_text": "Simplify employee management with LBS-HR. From recruitment to payroll, handle all HR tasks in one place.",
        #     "ad_link": reverse("features") + "#hr"
        # },
        {
            "ad_header": "QuickSale",
            "ad_title": "Boost Your Sales with QuickSale",
            "ad_text": "Create Smart Quotes and Invoices, Manage leads, track performance, and close deals faster.",
            "ad_link": reverse("features") + "#sales"
        },
        {
            "ad_header": "SkoolBit",
            "ad_title": "Run Your School with SkoolBit",
            "ad_text": "Manage school operations efficiently with SkoolBit. From admissions to grading, streamline all processes in one platform.",
            "ad_link": reverse("features") + "#SkoolBit"
        }
    ]
    context = {
        "testimonials": testimonials,
        "show_feature": True,
        "ads": ads,
        "year": 2025,
    }
    return render(request, "index.html", context)

def contact_us_view(request):
    """Manages the customer conatc form.
    """
    
    context = {
        "show_feature": False,
        "year": 2025,
    }
    if request.method == "POST":
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        # Prepare email content
        email_subject = f"New Inquiry about {subject.capitalize()} from {email}"
        email_body = f"Email: {email}\nSubject: {subject}\n\nMessage:\n{message}"
        sender_email = settings.DEFAULT_FROM_EMAIL
        recipient_emails = [settings.ADMIN_USER_EMAIL]

        # Send email
        send_mail(
            email_subject,
            email_body,
            sender_email,
            recipient_emails,
            fail_silently=False,
        )

        messages.success(
            request, "Thank you for reaching out. We will respond to your inquiry soon.")
        return redirect("contact_us")

    return render(request, "commanddesk/contact_us.html", context)


def features(request):
    """Renders the features page
    """
    context = {'show_feature':True,"year": 2025,}

    return render(request, "commanddesk/features.html", context)

def pricing(reqeust):
    """Renders the pricing page
    """
   
    context = {
        "show_feature": True,"year": 2025,

    }
    return render(reqeust, "commanddesk/pricing.html", context)

# Accounts views
def accounts_reports_view(request):
    return render(request, 'accounts/reports.html')

# costs views
def cost_estimates_view(request):
    return render(request, 'costs/estimates.html')

def platform_costs_view(request):
    return render(request, 'costs/platform.html')


def submit_testimonial(request):
    """Handles the submission of customer testimonials."""
    if request.method == 'POST':
        form = TestimonialForm(request.POST)
        if form.is_valid():
            testimonial = form.save(commit=False)
            # Link the testimonial to the authenticated user (if available)
            if request.user.is_authenticated:
                testimonial.user = request.user
            # Auto Approve the testimonial if rating is above 3
            if testimonial.rating > 3:
                testimonial.is_approved = True
            testimonial.save()
            messages.success(request, 'Thank you for your testimonial!')
            return redirect('view_testimonials')
    else:
        form = TestimonialForm()

    return render(request, 'submit_testimonial.html', {'form': form})

def view_testimonials(request):
    """Renders customer testimonials page
    """
    testimonials = Testimonial.objects.filter(is_approved=True)
    return render(request, 'view_testimonials.html', {'testimonials': testimonials})


def lipila_promos(request):
    """Manages promotions run by lbs
    """
    promos = None
    return render(request, 'promos.html', {'promos': promos})



def terms_view(request):
    return render(request, "commanddesk/info/terms.html")


def privacy_policy_view(request):
    return render(request, "commanddesk/info/privacy.html")


def cookie_policy_view(request):
    return render(request, "commanddesk/info/cookies.html")

