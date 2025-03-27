from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.utils.timezone import now
from django.urls import reverse
from django.contrib import messages

# Custom modules
from commanddesk.decorators import custom_login_required
from api.utils import generate_reference
from lipila.models import Product, PosTransaction, Discount
from lipila.utils import generate_pdf_receipt, get_user_business
from commanddesk.models import Businesse


@custom_login_required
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


@custom_login_required
def list_products(request):
    business = Businesse.objects.get(owner=request.user)
    products = Product.objects.filter(business=business).prefetch_related("discounts")
    context = {
        "products": products,
    }
    return render(request, "lipila/admin/products_list.html", context)


@custom_login_required
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    start_time = now()
    discount, created = Discount.objects.get_or_create(
        product=product,
        defaults={"value": 0, "discount_type": "percentage", "start_time": start_time},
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


@custom_login_required
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted successfully")
    return redirect("lipila:list_products")


@custom_login_required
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


# @custom_login_required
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
        if discount.discount_type == "percentage":
            discounted_price = product.price * (1 - discount.value / 100)
        elif discount.discount_type == "fixed":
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


def invoice(request):
    return render(request, "lipila/invoice.html")


# HR Manager Views
@custom_login_required
def hr_dashboard_view(request):
    return render(request, 'lipila/hr/dashboard.html')

@custom_login_required
def hr_employees_view(request):
    employees = get_user_business(request.user).employees.all()
    context = {
        "employees": employees,
    }
    return render(request, 'lipila/hr/employees.html', context)

@custom_login_required
def hr_employee_add_view(request):
    return render(request, 'lipila/hr/employee_add.html')

def hr_payslip_view(request):
    return render(request, 'lipila/hr/payslip.html')

@custom_login_required
def hr_payroll_view(request):
    return render(request, 'lipila/hr/payroll.html')

@custom_login_required
def hr_payroll_create_view(request):
    return render(request, 'lipila/hr/payroll_create.html')

def hr_recruitment_view(request):
    return render(request, 'lipila/hr/recruitment.html')

def hr_performance_view(request):
    return render(request, 'lipila/hr/performance.html')

# School Manager Views
def sm_dashboard_view(request):
    return render(request, 'lipila/sm/dashboard.html')


