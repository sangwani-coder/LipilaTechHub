from django.shortcuts import (
    render, redirect, get_object_or_404,
    get_list_or_404
)
from django.http import HttpResponse
from django.utils.timezone import now
from django.contrib import messages
from django.shortcuts import render, redirect

# Custom modules
from commanddesk.decorators import custom_login_required
from commanddesk.models import Businesse, Department, Employee, PayrollPeriod, PayrollRecord
from lipila.models import Product, PosTransaction, Discount
from lipila.utils import generate_pdf_receipt, get_user_business
from lipila.forms import (
    EmployeeForm, DepartmentCreateForm, EmployeeQuickCreateForm,
    PayrollRecordForm, PayrollPeriodForm)

@custom_login_required
def product_add(request):
    """
    Adds a product to the database.
    """
    if request.method == "POST":
        business = Businesse.objects.get(owner=request.user)
        name = request.POST.get("product_name")
        price = request.POST.get("price")
        description = request.POST.get("description")
        currency = request.POST.get("currency")

        product = Product.objects.create(
            business=business,
            name=name,
            price=price,
            currency=currency,
            description=description,
            created_by=request.user,
        )
        product.save()
        messages.success(request, f"Product {name} added successfully")
        # rerender the product_add view is save_and_another is clicked
        if request.POST.get("save_and_another"):
            return render(request, "lipila/product_add")
        # redirect to products_list view if save is clicked
        return redirect("lipila:products_list")
    return render(request, "lipila/sales/product_add.html")

@custom_login_required
def product_detail(request, pk):
    """
    Displays the details of a product.
    """
    product = get_object_or_404(Product, pk=pk)

    return render(request, "lipila/sales/product_detail.html", {'product': product})

@custom_login_required
def products_list(request):
    """
    Displays all products in the database.
    """
    business = Businesse.objects.get(owner=request.user)
    products = Product.objects.filter(business=business).prefetch_related("discounts")
    context = {
        "products": products,
    }
    return render(request, "lipila/sales/products_list.html", context)


@custom_login_required
def product_edit(request, pk):
    """
    Edit the details of a product.
    """
    product = get_object_or_404(Product, pk=pk)
    start_time = now()
    discount, created = Discount.objects.get_or_create(
        product=product,
        defaults={"value": 0, "discount_type": "percentage", "start_time": start_time},
    )

    if request.method == "POST":
        product.name = request.POST.get("product_name")
        product.price = request.POST.get("price")
        product.description = request.POST.get("description")
        product.currency = request.POST.get("currency")
        discount.value = request.POST.get("discount")
        discount.discount_type = request.POST.get("discount-type")
        discount.start_date = request.POST.get("start_date")
        product.updated_by = request.user
        product.updated_on = now()
        product.save()
        discount.save()
        messages.success(request, f"Product {product.name} updated successfully")
        return redirect("lipila:products_list")
    context = {
        "product": product,
        "discount": discount if discount else created,
    }
    return render(request, "lipila/sales/product_edit.html", context)


@custom_login_required
def product_delete(request, pk):
    """Removes a product from database"""
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted successfully")
    return redirect("lipila:products_list")


@custom_login_required
def pos_view(request):
    """
    Renders the POS page.
    """
    business = Businesse.objects.get(owner=request.user)
    try:
        products = Product.objects.filter(business=business)
    except Product.DoesNotExist:
        products = None
    context = {
        "products": products,
    }
    return render(request, "lipila/admin/pos.html", context)


@custom_login_required
def generate_receipt(request, pk):
    """
    Generates a request
    """
    business = get_user_business(request.user)
    transaction = get_object_or_404(PosTransaction, id=pk)
    pdf = generate_pdf_receipt(business, transaction)
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="receipt_{pk}.pdf"'

    return response


def add_discount(request, pk):
    """
    Adds discount to product.
    """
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
        "lipila/sales/product_detail.html",
        {
            "product": product,
            "discounted_price": discounted_price,
            "discount": discount if applicable_discounts else None,
        },
    )


def invoice(request):
    """
    Renders the invoice page.
    """
    return render(request, "lipila/invoice.html")


# HR Manager Views
@custom_login_required
def hr_dashboard_view(request):
    """
    Renders the HR dashboard.
    """
    return render(request, 'lipila/hr/dashboard.html')

@custom_login_required
def hr_employees_view(request):
    """
    Renders a page listing all employees.
    """
    employees = get_user_business(request.user).employees.all()
    context = {
        "employees": employees,
    }
    return render(request, 'lipila/hr/employees_list.html', context)

@custom_login_required
def hr_employee_add_view(request):
    """
    Add and employee
    """
    company = get_user_business(request.user)
    if request.method == 'POST':
        form = EmployeeQuickCreateForm(request.POST)
        if form.is_valid():
            employee = form.save(commit=False)
            employee.company = company
            employee.save()
            messages.success(request, 'Success: Employee added.')
            return redirect('lipila:hr_employees')

    form = EmployeeQuickCreateForm()
    return render(request, 'lipila/hr/employee_add.html', {'form': form})


@custom_login_required
def hr_employee_detail(request, pk):
    """
    Manage an employee
    """
    employee = get_object_or_404(Employee, pk=pk)
    return render(request, 'lipila/hr/employee_detail.html',
                  {'employee':employee})

@custom_login_required
def hr_employee_edit_view(request, pk):
    """
    Edit an employee
    """
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            messages.success(request, 'Success: Employee updated.')
            return redirect('lipila:hr_employees')
    else:
        form = EmployeeForm(instance=employee)
    return render(request, 'lipila/hr/employee_edit.html',
                  {'form': form, 'employee': employee})

def hr_payslip_view(request):
    """
    Render the payslip page.
    """
    return render(request, 'lipila/hr/payslip.html')

@custom_login_required
def create_payroll_record(request):
    """Manages payroll record creation"""    
    if request.method == 'POST':
        form = PayrollRecordForm(request.POST, request=request)
        if form.is_valid():
            payroll_record = form.save()
            messages.success(request, "Record added to payroll")
            return redirect('lipila:hr_payroll_detail', pk=payroll_record.pk)
    else:
        form = PayrollRecordForm(request=request)
    
    return render(request, 'lipila/hr//payroll_edit.html', {'form': form})

@custom_login_required
def create_payroll_period(request):
    """Manages payroll period creation"""    
    if request.method == 'POST':
        form = PayrollPeriodForm(request.POST)
        if form.is_valid():
            payroll_record = form.save(commit=False)
            payroll_record.company = get_user_business(request.user)
            payroll_record.created_by = request.user
            payroll_record.save()
            messages.success(request, f"Payroll # {payroll_record.id} Created")
            return redirect('lipila:hr_payroll')
    else:
        form = PayrollPeriodForm()
    
    return render(request, 'lipila/hr/payroll_create.html', {'form': form})

@custom_login_required
def hr_payroll_view(request):
    """
    render the payrol page.
    """
    company = get_user_business(request.user)
    payroll = PayrollPeriod.objects.filter(company=company)
    payrolls = payroll.get_payroll_records(company)
    return render(request, 'lipila/hr/payroll_list.html', {'payrolls':payrolls})


@custom_login_required
def payroll_detail(request, pk):
    """
    render details of a payroll.
    """
    payroll = get_object_or_404(PayrollPeriod, pk=pk)
    return render(request, 'lipila/hr/payroll_detail.html', {'payroll':payroll})

@custom_login_required
def payroll_edit(request, pk):
    """Handles payroll edit"""
    payroll = get_object_or_404(PayrollPeriod, pk=pk)
    form = PayrollRecordForm(request=request)
    return render(request, 'lipila/hr/payroll_edit.html', {'payroll':payroll, 'form':form})

def hr_recruitment_view(request):
    """
    Handle recruitment functionality.
    """
    return render(request, 'lipila/hr/recruitment.html')

def hr_performance_view(request):
    """Handle performance review functionality."""
    return render(request, 'lipila/hr/performance.html')

def hr_create_department(request):
    """
    Create a company department
    """
    if request.method == 'POST':
        form = DepartmentCreateForm(request.POST)
        if form.is_valid():
            department = form.save(commit=False)
            department.business = get_user_business(request.user)
            department.save()
            messages.success(request, 'Success: Department added.')
            return redirect('lipila:hr_departments')
    form = DepartmentCreateForm()
    return render(request, 'lipila/hr/department_add.html', {'form': form})

def hr_create_department_from_modal(request):
    """
    Create a company department from a modal form
    """
    if request.method == 'POST':
        name = request.POST.get('department_name')
        department = Department.objects.create(
            name=name,
            business=get_user_business(request.user)
        )
        department.save()
        form = EmployeeForm()
        return render(request, 'lipila/hr/employee_add.html', {'form': form})
        

def hr_delete_department(request, pk):
    """
    Delete a department
    """
    department = get_object_or_404(Department, id=pk)
    department.delete()
    messages.success(request, 'Success: Department deleted.')
    return redirect('lipila:hr_departments')

def hr_departments_view(request):
    """
    Render the departments page.
    """
    departments = get_list_or_404(Department, business=get_user_business(request.user))
    return render(request, 'lipila/hr/departments.html', {'departments': departments})

def hr_edit_department(request, pk):
    """
    Edit a department update data from form data sent on modal form
    """
    department = get_object_or_404(Department, id=pk)
    if request.method == 'POST':
        form = DepartmentCreateForm(request.POST, instance=department)
        if form.is_valid():
            form.save()
            messages.success(request, 'Success: Department updated.')
            return redirect('lipila:hr_departments')
    else:
        form = DepartmentCreateForm(instance=department)
    return render(request, 'lipila/hr/department_edit.html',
                  {'form': form, 'department': department})
    
# School Manager Views
def sm_dashboard_view(request):
    """Render the school dashboard."""
    return render(request, 'lipila/sm/dashboard.html')
