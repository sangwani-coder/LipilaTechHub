
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect

def custom_login_required(view_func):
    """Decorator to add a message when login is required."""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "You must log in to access this page.")
            return redirect('lipila:login')  # Redirect to your login page
        return view_func(request, *args, **kwargs)
    return wrapper
