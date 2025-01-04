from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from api.utils import generate_reference
import requests
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib import messages
from lipila.models import Businesse
from CommandDesk.models import Collection
from CommandDesk.utils import update_transaction_status, create_transaction
from .models import AppRegistration

MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK

from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from .models import AppRegistration
from .forms import AppRegistrationForm
from django.urls import reverse
from django.contrib.auth import logout

def docs_view(request):
    return render(request, "lipila_sdk/docs.html")


def signup_view(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("dashboard")
    else:
        form = UserCreationForm()
    return render(request, "lipila_sdk/signup.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            # Redirect to 'next' if provided, otherwise to a default page
            next_url = request.GET.get("next", "console")
            return redirect(next_url)
    else:
        form = AuthenticationForm()
    return render(request, "lipila_sdk/login.html", {"form": form})


@login_required
def dashboard_view(request):
    try:
        business = (
            request.user.businesse_entities.first()
        )  # Access the related Businesse instance
        if business:
            # Set business information in the session
            request.session["business_name"] = business.name
            request.session["unique_id"] = business.unique_id
        else:
            messages.info(request, "You do not have a business account.")
            return redirect("lipila:register_business")
    except Businesse.DoesNotExist:
        request.session["business_name"] = request.user.username

    if request.method == "POST":
        form = AppRegistrationForm(request.POST)
        if form.is_valid():
            app = form.save(commit=False)
            app.owner = request.user
            app.save()
            return redirect("console")
    else:
        form = AppRegistrationForm()
    apps = AppRegistration.objects.filter(owner=request.user)
    context = {
            "business_name": business.name,
            "unique_id": business.unique_id,
            "form": form,
            "apps": apps,
        }
    return render(request, "lipila_sdk/dashboard.html", context)


@csrf_exempt
def submit_bill_collection(request):
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("mobile_number")
        provider = request.POST.get("provider")
        amount = request.POST.get("amount")
        app_id = request.POST.get("appId")
        description = request.POST.get("description")
        user_reference_id = generate_reference()

        if request.user.is_authenticated:
            owner = request.user
        else:
            try:
                app = AppRegistration.objects.get(api_key=app_id)
            except AppRegistration.DoesNotExist:
                return JsonResponse(
                    {"status": "error", "message": "App not found"}, status=404
                )

        api_url = MTN_API_URL if provider == "mtn" else AIRTEL_API_URL

        owner = app.owner
        related_entity = AppRegistration.objects.get(unique_id=app.unique_id)
        transaction = create_transaction(
            owner, related_entity, amount, mobile_number, description
        )

        transaction = Collection.objects.create(
            owner=owner,
            amount=amount,
            description=description,
            reference=user_reference_id,
            payer_msisdn=mobile_number,
        )

        # Make the POST request to the API endpoint
        response = requests.post(
            api_url + "?transaction=payment",
            json={
                "payer": mobile_number,
                "amount": amount,
                "reference": description,
                "wallet_type": provider.upper(),
                "user_reference_id": user_reference_id,
                "api_user": owner.pk,
            },
        )

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "processing"
            transaction.save()

            # Check the payment status
            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/"
            )
            if payment_status_response.status_code == 200:
                status_update = payment_status_response.json().get("message")
                response_data, response_status = update_transaction_status(
                    transaction.reference, status_update
                )
                return JsonResponse(response_data, status=response_status)
            else:
                return JsonResponse(
                    payment_status_response.json(),
                    status=payment_status_response.status_code,
                )
        else:
            transaction.status = "failed"
            transaction.save()
            return JsonResponse(
                {
                    "success": False,
                    "message": "Payment failed.",
                },
                status=200,
            )
    return JsonResponse(
        {"status": "error", "message": "Invalid request method"}, status=400
    )


def logout_view(request):
    logout(request)
    return redirect(reverse("login"))
