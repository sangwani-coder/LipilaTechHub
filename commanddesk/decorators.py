
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.http import urlencode
from django.urls import reverse
from .models import Business


def admin_role_required(view_func):
    """Decorator to check that user has an admin role."""
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'admin':
            messages.error(request, "You do not have permission to access this page.")
            return redirect("skoolbit:user_dashboard")
        return view_func(request, *args, **kwargs)
    return wrapper

def teacher_profile_required(view_func):
    """Decorator to check that user has a teacher profile."""
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'teacher':
            messages.error(request, "You do not have permission to access this page.")
            return redirect("skoolbit:user_dashboard")
        return view_func(request, *args, **kwargs)
    return wrapper

def school_account_required(view_func):
    """Decorator to check that businesses in education category can access view.
    and user is administrator of that business
    """
    def wrapper(request, *args, **kwargs):
        try:
            if request.user.role != 'admin':
                messages.error(request, "You do not have permission to access this page.")
                return redirect("skoolbit:user_dashboard")
            business = Business.objects.get(admin=request.user)
            if business.category == 'education':
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, "You do not have permission to access this page.")
                return redirect("console")
        except Business.DoesNotExist:
            messages.error(request, "You must have a business account to access this feature.")
            return redirect("accounts:register_business")
    return wrapper

def business_account_required(view_func):
    """Decorator to check that users with business account can access the view."""
    def wrapper(request, *args, **kwargs):
        try:
            Business.objects.get(admin=request.user)
            return view_func(request, *args, **kwargs)
        except Business.DoesNotExist:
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
        if hasattr(request.user, 'business_entities'):
            Business.objects.filter(admin=request.user)
            business = Business.objects.get(admin=request.user)
            if business.is_premium:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, "This feature is only available to premium users.")
                return redirect("console")
        else:
            messages.error(request, "You must have a business account to access this feature.")
            return redirect("accounts:register_business")
    return wrapper