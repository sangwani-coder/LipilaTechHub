from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils.timezone import now
from django.shortcuts import render
from django.urls import reverse
from django.http import JsonResponse
from django.contrib import messages
from django.conf import settings
from django.shortcuts import redirect
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# Custom modules
from api.utils import generate_reference
from CommandDesk.models import Withdrawal, Disbursement
from CommandDesk.utils import create_transaction, update_transaction_status
from lipila.models import Businesse, Product, PosTransaction, Discount
from lipila.utils import generate_pdf_receipt, get_user_business, save_pos_transaction

# Get the API URLs from the settings
MTN_API_URL = settings.MTN_API_URL
AIRTEL_API_URL = settings.AIRTEL_API_URL
STATUS_URL = settings.LIPILA_STATUS_CALLBACK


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
