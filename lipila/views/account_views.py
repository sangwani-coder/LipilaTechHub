
import requests
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, authenticate

# Custom modules
from lipila.forms import UserRegistrationForm, BusinesseForm
from lipila.models import Businesse, UserPayLaterAccount


def register_consumer(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            UserPayLaterAccount.objects.create(user=user, credit_limit=0)
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("lipila:consumer_dashboard", user=request.user)
        else:
            messages.error(request, "Invalid form data. Please try again.")
            form = UserRegistrationForm()
            return render(request, "accounts/register.html", {"form": form})
    else:
        form = UserRegistrationForm()
    return render(request, "accounts/register.html", {"form": form})
 

def register_user(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            login(request, user)
            return redirect("lipila:register_business")
    else:
        form = UserRegistrationForm()
    return render(request, "accounts/register_user.html", {"form": form})


def register_business(request):
    if request.method == "POST":
        form = BusinesseForm(request.POST)
        if form.is_valid():
            business = form.save(commit=False)
            business.owner = request.user
            business.save()
            messages.success(request, "Business account created successfully.")
            return redirect("lipila:dashboard", user=request.user)
    else:
        form = BusinesseForm()
    return render(request, "accounts/register_business.html", {"form": form})


def login_view(request):
    
    if request.method == "POST":
        username_or_email = request.POST.get("username_or_email")
        password = request.POST.get("password")

        # Try authenticating with username or email
        user = authenticate(request, username=username_or_email, password=password)

        if user is None:
            # If no user is found with the username, try email authentication
            from django.contrib.auth.models import User

            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(
                    request, username=user_obj.username, password=password
                )
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            messages.success(
                request,
                "Successfully logged in. Welcome to Lipila online Bill Transaction",
            )
            try:
                UserPayLaterAccount.objects.get(user=user)
                success_url = request.build_absolute_uri(reverse("lipila:consumer_dashboard", kwargs={"user": user.username}))
            except UserPayLaterAccount.DoesNotExist:
                success_url = request.build_absolute_uri(reverse("lipila:dashboard", kwargs={"user": user.username}))
            data = {
                'success_url': success_url,
                'success': True
            }
            return JsonResponse(data)
        else:
            fail_url = requests.build_absolute_uri(reverse("lipila:login"))
            data = {
                'fail_url': fail_url,
                'success': False
            }
            return JsonResponse(data)
            messages.error(request, "Invalid credentials. Please try again.")

    return render(request, "accounts/login.html")


def logout_view(request):
    # Logout the user and redirect to the login page
    logout(request)
    return redirect(reverse("lipila:login"))

