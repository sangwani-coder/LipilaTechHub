from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.core.paginator import Paginator
from django.utils import timezone
from django.urls import reverse
from commanddesk.decorators import custom_login_required
from .models import Transaction, Testimonial
from .forms import TestimonialForm


@custom_login_required
def staff_dashboard_view(request):
    """
    Renders the admin dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    # Get transactions (Collections, Withdrawals)
    transactions_list = Transaction.objects.filter(owner=request.user).order_by("-created_on")
    paginator = Paginator(transactions_list, 10)
    page_number = request.GET.get("page")
    transactions = paginator.get_page(page_number)
    context = {
        "transactions": transactions,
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