
import requests
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, authenticate

from django.core.mail import send_mail
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.sites.shortcuts import get_current_site

# Custom modules
from lipila.forms import UserRegistrationForm, BusinesseForm, BusinessSignupForm
from lipila.models import UserPayLaterAccount
from CommandDesk.models import Businesse
from lipila.tokens import business_activation_token  # Custom token generator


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
 

def register_account_admin(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            messages.success(request, "Account created successfully. Add Business Details")
            login(request, user)
            return redirect("lipila:register_business")
    else:
        form = UserRegistrationForm()
    return render(request, "accounts/register_account_admin.html", {"form": form})


def register_business(request):
    if request.method == "POST":
        form = BusinessSignupForm(request.POST)
        if form.is_valid():
            business = form.save(commit=False)
            business.owner = request.user
            business.save()

            # Send confirmation email
            current_site = get_current_site(request)
            subject = "Activate Your Business Account"
            message = f"""
                Hi {business.owner.username},
                Please click the link below to activate your business account:
                http://{current_site.domain}{reverse('lipila:activate_business', args=[
                    urlsafe_base64_encode(force_bytes(business.pk)),
                    business_activation_token.make_token(business)
                ])}
                """
            send_mail(subject, message, "noreply@lipila.com", [business.owner.email])

            messages.success(request, "Business account created. Please check your email to activate it.")
            return redirect("lipila:dashboard")
    else:
        form = BusinessSignupForm()
    return render(request, "accounts/register_business.html", {"form": form})


def activate_business(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        business = Businesse.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Business.DoesNotExist):
        business = None

    if business is not None and business_activation_token.check_token(business, token):
        business.is_active = True
        business.save()
        messages.success(request, "Your business account has been activated!")
    else:
        messages.error(request, "Invalid activation link.")

    return redirect("lipila:dashboard")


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
                Businesse.objects.get(owner=user)
                success_url = request.build_absolute_uri(reverse("lipila:dashboard"))
            except Businesse.DoesNotExist:
                success_url = request.build_absolute_uri(reverse("lipila:consumer_dashboard", kwargs={"user": user.username}))
                success_url = request.build_absolute_uri(reverse("lipila:dashboard"))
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

