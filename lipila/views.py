from django.shortcuts import render, redirect
from django.http import JsonResponse
import requests
from api.utils import generate_reference
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, authenticate
# Define your API endpoints
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
from django.core.paginator import Paginator
from CommandDesk.models import Transaction
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required

def register_view(request):
    return render(request, 'register.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('lipila:bill_collection')

    if request.method == 'POST':
        username_or_email = request.POST.get('username_or_email')
        password = request.POST.get('password')

        # Try authenticating with username or email
        user = authenticate(request, username=username_or_email, password=password)

        if user is None:
            # If no user is found with the username, try email authentication
            from django.contrib.auth.models import User
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            messages.success(request, "Successfully logged in.")
            return redirect('lipila:bill_collection')
        else:
            messages.error(request, "Invalid credentials. Please try again.")

    return render(request, "login.html")

@login_required
def dashboard_view(request):
    transactions_list = Transaction.objects.filter(owner=request.user).order_by('-date')
    paginator = Paginator(transactions_list, 10)  # 10 transactions per page
    page_number = request.GET.get('page')
    transactions = paginator.get_page(page_number)
    return render(request, 'lipila/dashboard.html', {'transactions': transactions})

@login_required
def transaction_history_view(request):
    transactions_list = Transaction.objects.filter(owner=request.user).order_by('-date')
    paginator = Paginator(transactions_list, 10)  # 10 transactions per page
    page_number = request.GET.get('page')
    transactions = paginator.get_page(page_number)
    return render(request, 'lipila/transaction_history.html', {'transactions': transactions})


@login_required
def help_view(request):
    # Logic for the help page (FAQs, contact form, etc.)
    context = {
        'page_title': 'Help'
    }
    return render(request, 'lipila/help.html', context)

def logout_view(request):
    # Logout the user and redirect to the login page
    logout(request)
    return redirect(reverse('lipila:login'))


def terms_view(request):
    context = {
        'page_title': 'Terms'
    }
    return render(request, 'lipila/terms.html', context)

def privacy_policy_view(request):
    context = {
        'page_title': 'Privacy'
    }
    return render(request, 'lipila/privacy.html', context)

# @login_required
def bill_collection_view(request):
    if request.user.is_authenticated:
        try:
            api_user = request.user
        except User.DoesNotExist:
            pass
        return render(request, "bill_collection.html", {
            "client": api_user,
        })
    return render(request, "login.html")


def submit_bill_collection_view(request):
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        client = request.POST.get("client")
        description = request.POST.get("description")
        user_reference_id = generate_reference()
        try:
            api_user = User.objects.get(username=client)
        except (User.DoesNotExist, UnboundLocalError):
            return JsonResponse({'status': 'error', 'message': 'User not found'}, status=404)

        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == 'mtn' else AIRTEL_API_URL

        # Make the POST request to the API endpoint
        response = requests.post(api_url + '?transaction=payment', json={
            "payer": mobile_number,
            "amount": amount,
            "reference": description,
            "wallet_type": provider.upper(),
            "user_reference_id": user_reference_id,
            "api_user": api_user.pk,
        })

        # Check if the API response was successful
        if response.status_code == 201:
            return render(request, 'success.html')
        else:
            return render(request, 'failed.html')