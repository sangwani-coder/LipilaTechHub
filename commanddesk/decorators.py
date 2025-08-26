
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.http import urlencode
from django.urls import reverse
from .models import Businesse


def school_account_required(view_func):
    """Decorator to check that businesses in education category can access view."""
    pass

def business_account_required(view_func):
    """Decorator to check that users with business account can access the view."""
    def wrapper(request, *args, **kwargs):
        try:
            Businesse.objects.get(owner=request.user)
            return view_func(request, *args, **kwargs)
        except Businesse.DoesNotExist:
            messages.error(request, "You must have a business account to access this feature.")
            return redirect("accounts:register_business")
    return wrapper

def custom_login_required(view_func):
    """Decorator to add a message when login is required and redirect back after login."""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "You must log in to access this page.")
            next_url = request.get_full_path()  # Capture the current URL
            login_url = f"{reverse('accounts:login')}?{urlencode({'next': next_url})}"
            return redirect(login_url)  # Redirect to login with `next` param
        return view_func(request, *args, **kwargs)
    return wrapper


def premium_account_required(view_func):
    """Decorator to check that users with premium account business can access the view."""
    def wrapper(request, *args, **kwargs):
        if hasattr(request.user, 'businesse_entities'):
            Businesse.objects.filter(owner=request.user)
            business = Businesse.objects.get(owner=request.user)
            if business.is_premium:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, "This feature is only available to premium users.")
                return redirect("lbs:dashboard")
        else:
            messages.error(request, "You must have a business account to access this feature.")
            return redirect("accounts:register_business")
    return wrapper