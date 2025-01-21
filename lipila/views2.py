from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import requests
from api.utils import generate_reference
from django.shortcuts import render
from CommandDesk.models import Withdrawal, Disbursement
from lipila.models import Businesse, Product, PosTransaction, Discount
from django.urls import reverse
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from CommandDesk.utils import create_transaction, update_transaction_status
from django.shortcuts import redirect
from .utils import generate_pdf_receipt, get_user_business, save_pos_transaction
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils.timezone import now


# Get the API URLs from the settings
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


@login_required
def disbursement_transactions(request):
    transactions = Disbursement.objects.all()
    return render(request, "lipila/admin/disbursement_transactions.html", {"transactions": transactions})

@login_required
def disbursement_view(request):
    withdrawal_requests = Withdrawal.objects.filter(status="pending")
    return render(
        request,
        "lipila/admin/disbursement.html",
        {"withdrawal_requests": withdrawal_requests},
    )


@login_required
def approve_withdrawal(request, pk):

    if request.method == "POST":
        withdraw = Withdrawal.objects.get(pk=pk)
        amount = withdraw.amount
        account_number = withdraw.account_number
        reference = withdraw.reference
        wallet_type = withdraw.wallet_type.lower()
        description = f"Payment to {account_number}" 
       
        transaction = create_transaction(
            request,
            request.user,
            withdraw,     
            amount,
            account_number,
            reference,
            description,
            transaction_type="disbursement",
        )

        api_url = MTN_API_URL if wallet_type == "mtn" else AIRTEL_API_URL

        # Make the POST request to the API endpoint
        response = requests.post(
            api_url + "?transaction=disbursement",
            json={
                "payee": account_number,
                "amount": str(amount),
                "reference": description,
                "wallet_type": wallet_type,
                "user_reference_id": reference,
                "api_user": request.user.id,
            },
        )

        # Check if the API response was successful
        if response.status_code == 201:
            transaction.status = "processing"
            transaction.save()
            messages.success(request, f"Payment to  {account_number} Sent Successfully.")
            # Check the payment status

            payment_status_response = requests.get(
                f"{STATUS_URL}/{transaction.reference}/"
            )

            status_update = payment_status_response.json().get("message")
            update_transaction_status(transaction.reference, status_update)
            return redirect("lipila:disbursement")
        else:
            messages.error(request, "Payment failed! Try again later.")
            transaction.status = "failed"
            transaction.save()
            return redirect("lipila:disbursement")
    messages.error(request, "Method not allowed")
    return render(request, "failed.html")


@login_required
def reject_withdrawal(request, pk):
    if request.method == "POST":
        obj = Withdrawal.objects.get(pk=pk)
        reason = request.POST.get("reason")
        messages.success(request, f"{obj} Rejected: {reason}")
        return render(request, "success.html")


@login_required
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
                "amount": str(amount),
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
            "lipila/admin/disbursement.html",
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


@login_required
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
    return render(request, "lipila/admin/product_add.html")


@login_required
def list_products(request):
    business = Businesse.objects.get(owner=request.user)
    products = Product.objects.filter(business=business).prefetch_related("discounts")
    context = {
        "products": products,
    }
    return render(request, "lipila/admin/products_list.html", context)


@login_required
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    start_time = now()
    discount, created = Discount.objects.get_or_create(
        product=product,
        defaults={"value": 0, "discount_type": "PERCENTAGE", "start_time": start_time},
    )

    if request.method == "POST":
        product.name = request.POST.get("product_name")
        product.price = request.POST.get("price")
        product.stock = request.POST.get("quantity")
        product.description = request.POST.get("description")
        product.currency = request.POST.get("currency")
        discount.value = request.POST.get("discount")
        discount.discount_type = request.POST.get("discount-type")
        discount.start_date = request.POST.get("start_date")
        product.save()
        discount.save()
        messages.success(request, f"Product {product.name} updated successfully")
        return redirect("lipila:list_products")
    context = {
        "product": product,
        "discount": discount if discount else created,
    }
    return render(request, "lipila/admin/product_edit.html", context)


@login_required
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted successfully")
    return redirect("lipila:list_products")


@login_required
def pos_view(request):
    business = Businesse.objects.get(owner=request.user)
    try:
        products = Product.objects.filter(business=business)
    except Product.DoesNotExist:
        products = None
    context = {
        "products": products,
    }
    return render(request, "lipila/admin/pos.html", context)


@login_required
def process_pos_cash_transaction(request):
    if request.method == "POST":
        business = get_user_business(request.user)
        items = request.POST.get("items")
        cost = request.POST.get("cost")
        cash = request.POST.get("cash")
        change = request.POST.get("change")
        transaction = save_pos_transaction(business, items, cost, cash, change)
        messages.success(request, f"Transaction {transaction} added successfully")

        if request.POST.get("action") == "cash_payment_receipt":
            return redirect(
                reverse("lipila:generate_receipt", kwargs={"pk": transaction.id})
            )
        else:
            return redirect("lipila:pos")

    return render(request, "lipila/admin/pos.html")


# @login_required
def generate_receipt(request, pk):
    transaction = get_object_or_404(PosTransaction, id=pk)
    pdf = generate_pdf_receipt(transaction)
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="receipt_{pk}.pdf"'

    return response


def add_discount(request, pk):
    product = get_object_or_404(Product, id=pk)
    discounts = product.discounts.filter(start_time__lte=now())
    applicable_discounts = [d for d in discounts if d.is_active()]
    discounted_price = product.price

    if applicable_discounts:
        discount = applicable_discounts[0]  # Choose the first active discount
        if discount.discount_type == "PERCENTAGE":
            discounted_price = product.price * (1 - discount.value / 100)
        elif discount.discount_type == "FIXED":
            discounted_price = max(product.price - discount.value, 0)
        discount.usage_count += 1
        discount.save()

    return render(
        request,
        "lipila/admin/product_detail.html",
        {
            "product": product,
            "discounted_price": discounted_price,
            "discount": discount if applicable_discounts else None,
        },
    )


from .forms import UserEditForm, KYCEditForm, BusinesseForm
from .models import KYCData

@login_required
def profile_preview(request):
    profile = request.user
    kyc_data = KYCData.objects.get(user=profile)
    if kyc_data.is_verified == False:
        messages.info(request, "Your profile is not verified. Please update your profile.")
    context = {
        'profile': profile,
        'kyc_data': kyc_data,
    }
    return render(request, 'profile/profile_preview.html', context)


def business_profile_preview(request, unique_id):
    business = Businesse.objects.get(unique_id=unique_id)
    context = {
        'business_profile': business,
    }
    return render(request, 'profile/business_profile_preview.html', context)


def profile_edit(request):
    user = request.user
    try:
        kyc_data = user.kyc_data  # Access the OneToOne relationship
    except KYCData.DoesNotExist:
        kyc_data = KYCData.objects.create(user=user)  # Create if missing
   
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=user)
        kyc_form = KYCEditForm(request.POST, request.FILES, instance=kyc_data)
        
        if user_form.is_valid() and kyc_form.is_valid():
            user_form.save()
            kyc_form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('lipila:profile')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        user_form = UserEditForm(instance=user)
        kyc_form = KYCEditForm(instance=kyc_data)
       
    context = {
        'user_form': user_form,
        'kyc_form': kyc_form,
        'is_owner': True,
    }
    return render(request, 'profile/profile_edit.html', context)


@login_required
def business_profile_edit(request):
    user = request.user
    business = Businesse.objects.get(owner=user)
   
    if request.method == 'POST':
        business_form = BusinesseForm(request.POST, instance=business)

        if business_form.is_valid():
            business_form.save()
            messages.success(request, "Business Profile updated successfully.")
            return redirect('lipila:business_profile_preview', unique_id=business.unique_id)
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        business_form =BusinesseForm(instance=business)

    context = {
        'business_form': business_form,
    }
    return render(request, 'profile/business_profile.html', context)