
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.http import urlencode
from django.urls import reverse


def custom_login_required(view_func):
    """Decorator to add a message when login is required and redirect back after login."""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "You must log in to access this page.")
            next_url = request.get_full_path()  # Capture the current URL
            login_url = f"{reverse('lipila:login')}?{urlencode({'next': next_url})}"
            return redirect(login_url)  # Redirect to login with `next` param
        return view_func(request, *args, **kwargs)
    return wrapper