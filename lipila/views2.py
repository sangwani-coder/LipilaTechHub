from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import requests
from api.utils import generate_transaction_id, generate_reference
from django.shortcuts import render
from CommandDesk.models import Withdrawal
from lipila.models import Businesse, Product, PosTransaction
from django.contrib.auth.models import User
from django.urls import reverse
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from CommandDesk.utils import create_transaction, update_transaction_status
from django.shortcuts import redirect

# Get the API URLs from the settings
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


def disbursement_view(request):
    withdrawal_requests = Withdrawal.objects.filter(status="pending")
    return render(
        request,
        "lipila/disbursement.html",
        {"withdrawal_requests": withdrawal_requests},
    )


def approve_withdrawal(request, pk):
    obj = Withdrawal.objects.get(pk=pk)
    messages.success(request, f"{obj} Approved")
    return render(request, "success.html")


def reject_withdrawal(request, pk):
    obj = Withdrawal.objects.get(pk=pk)
    reason = request.POST.get("reason")
    messages.success(request, f"{obj} Rejected: {reason}")
    return render(request, "success.html")


def mtn_disbursement_view(request):
    if request.method == "POST":
        # Get data from the form submission
        mobile_number = request.POST.get("payee")
        provider = "mtn"
        amount = request.POST.get("amount")
        unique_id = request.POST.get("unique_id")
        description = request.POST.get("description")
        user_reference_id = generate_reference()

        # Get the payee of the store
        try:
            # get payee User instance
            payee = Businesse.objects.get(phone=mobile_number).owner
        except Businesse.DoesNotExist:
            messages.error(request, "Payee not found.")
            return render(request, "failed.html")

        # Determine the endpoint to call
        api_url = MTN_API_URL if provider == "mtn" else AIRTEL_API_URL

        payer = request.user
        transaction = create_transaction(
            request,
            payer,
            payee,
            amount,
            mobile_number,
            user_reference_id,
            description,
            transaction_type="disbursement",
        )

        # Make the POST request to the API endpoint
        response = requests.post(
            api_url + "?transaction=disbursement",
            json={
                "payer": mobile_number,
                "amount": amount,
                "reference": description,
                "wallet_type": provider,
                "user_reference_id": user_reference_id,
                "api_user": request.user.id,
            },
        )

        success_url = reverse("lipila:success")
        fail_url = reverse("lipila:fail")

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "processing"
            transaction.save()
            messages.success(request, f"Payment to  {payee} Sent Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/"
            )

            status_update = payment_status_response.json().get("message")
            update_transaction_status(transaction.reference, status_update)
            return JsonResponse(
                {"success": True, "success_url": success_url}, status=200
            )
        else:
            messages.error(request, "Payment failed! Try again later.")
            transaction.status = "failed"
            transaction.save()
            return JsonResponse({"success": False, "fail_url": fail_url}, status=200)

    if request.method == "GET":
        withdrawal_requests = Withdrawal.objects.filter(status="pending")
        return render(
            request,
            "lipila/disbursement.html",
            {"withdrawal_requests": withdrawal_requests},
        )


class AirtelDisbursementView(APIView):
    def get(self, request):
        return Response(
            {"message": "Airtel disbursement view"}, status=status.HTTP_200_OK
        )

    # not implemented yet
    def post(self, request):
        return Response(
            {"message": "Airtel disbursement view"}, status=status.HTTP_200_OK
        )


def pos_view(request):
    business = Businesse.objects.get(owner=request.user)
    try:
        products = Product.objects.filter(business=business)
    except Product.DoesNotExist:
        products = None
    context = {
        "products": products,
    }
    return render(request, "lipila/pos.html", context)


def add_product(request):
    if request.method == "POST":
        business = Businesse.objects.get(owner=request.user)
        name = request.POST.get("product_name")
        price = request.POST.get("price")
        stock = request.POST.get("quantity")
        description = request.POST.get("description")
        currency = request.POST.get("currency")

        product = Product.objects.create(
            business=business,
            name=name,
            price=price,
            currency=currency,
            stock=stock,
            description=description,
        )
        product.save()
        messages.success(request, f"Product {name} added successfully")
        # rerender the add_product view is save_and_another is clicked
        if request.POST.get("save_and_another"):
            return render(request, "lipila/add_product")
        # redirect to products_list view if save is clicked
        return redirect("lipila:list_products")
    return render(request, "lipila/product_add.html")


def list_products(request):
    business = Businesse.objects.get(owner=request.user)
    products = Product.objects.filter(business=business)
    context = {
        "products": products,
    }
    return render(request, "lipila/products_list.html", context)


def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.name = request.POST.get("product_name")
        product.price = request.POST.get("price")
        product.stock = request.POST.get("quantity")
        product.description = request.POST.get("description")
        product.currency = request.POST.get("currency")
        product.save()
        messages.success(request, f"Product {product.name} updated successfully")
        return redirect("lipila:list_products")
    context = {
        "product": product,
    }
    return render(request, "lipila/product_edit.html", context)

def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted successfully")
    return redirect("lipila:list_products")


def pos_transaction(request):
    if request.method == "POST":
        business = Businesse.objects.get(owner=request.user)
        product_id = request.POST.get("product")
        amount = request.POST.get("amount")
        currency = request.POST.get("currency")
        product = Product.objects.get(pk=product_id)
        transaction = PosTransaction.objects.create(
            business=business, amount=amount, currency=currency
        )
        transaction.save()
        messages.success(request, f"Transaction for {product.name} added successfully")
        return redirect("lipila:pos")
    return render(request, "lipila/pos.html")