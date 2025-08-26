from multiprocessing import context
from django.shortcuts import (
    render, redirect, get_object_or_404,
    get_list_or_404
)
from django.contrib import messages

from commanddesk.decorators import custom_login_required, business_account_required
from commanddesk.models import Department, Employee
from lipila.utils import get_business_profile
from lipila.forms import (
    EmployeeForm, DepartmentCreateForm, EmployeeQuickCreateForm)


def index(request):
    context = {
        "show_feature":True,"year":2025
    }

    return render(request, 'hr/index.html', context)

@business_account_required
@custom_login_required
def dashboard_view(request):
    """
    Renders the HR dashboard.
    """
    employees = get_business_profile(request.user).employees.all()
    context = {
        "employee_count": len(employees),
        "employees": employees,
    }
    return render(request, 'hr/dashboard.html', context)

# Employee Management Views
@custom_login_required
def employees_view(request):
    """
    Renders a page listing all employees.
    """
    employees = get_business_profile(request.user).employees.all()
    context = {
        "employees": employees,
    }
    return render(request, 'hr/employees_list.html', context)

@custom_login_required
def employee_add_view(request):
    """
    Add and employee
    """
    company = get_business_profile(request.user)
    if request.method == 'POST':
        form = EmployeeQuickCreateForm(request.POST)
        if form.is_valid():
            employee = form.save(commit=False)
            employee.company = company
            employee.save()
            messages.success(request, 'Success: Employee added.')
            return redirect('hr_hub:employee_list')

    form = EmployeeQuickCreateForm()
    return render(request, 'hr/employee_add.html', {'form': form})


@custom_login_required
def employee_detail(request, pk):
    """
    Manage an employee
    """
    employee = get_object_or_404(Employee, pk=pk)
    return render(request, 'hr/employee_detail.html',
                  {'employee':employee})

@custom_login_required
def employee_edit_view(request, pk):
    """
    Edit an employee
    """
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            messages.success(request, 'Success: Employee updated.')
            return redirect('hr_hub:employee_list')
    else:
        form = EmployeeForm(instance=employee)
    return render(request, 'hr/employee_edit.html',
                  {'form': form, 'employee': employee})

def recruitment_view(request):
    """
    Handle recruitment functionality.
    """
    return render(request, 'hr/recruitment.html')

def performance_reviews(request):
    """Handle performance review functionality."""
    return render(request, 'hr/performance.html')

def create_department(request):
    """
    Create a company department
    """
    if request.method == 'POST':
        form = DepartmentCreateForm(request.POST)
        if form.is_valid():
            department = form.save(commit=False)
            department.business = get_business_profile(request.user)
            department.save()
            messages.success(request, 'Success: Department added.')
            return redirect('hr_hub:departments')
    form = DepartmentCreateForm()
    return render(request, 'hr/department_add.html', {'form': form})

def create_department_from_modal(request):
    """
    Create a company department from a modal form
    """
    if request.method == 'POST':
        name = request.POST.get('department_name')
        department = Department.objects.create(
            name=name,
            business=get_business_profile(request.user)
        )
        department.save()
        form = EmployeeForm()
        return render(request, 'hr/employee_add.html', {'form': form})
        

def delete_department(request, pk):
    """
    Delete a department
    """
    department = get_object_or_404(Department, id=pk)
    department.delete()
    messages.success(request, 'Success: Department deleted.')
    return redirect('hr_hub:departments')

def departments_view(request):
    """
    Render the departments page.
    """
    departments = get_list_or_404(Department, business=get_business_profile(request.user))
    return render(request, 'hr/departments.html', {'departments': departments})

def edit_department(request, pk):
    """
    Edit a department update data from form data sent on modal form
    """
    department = get_object_or_404(Department, id=pk)
    if request.method == 'POST':
        form = DepartmentCreateForm(request.POST, instance=department)
        if form.is_valid():
            form.save()
            messages.success(request, 'Success: Department updated.')
            return redirect('hr_hub:departments')
    else:
        form = DepartmentCreateForm(instance=department)
    return render(request, 'hr/department_edit.html',
                  {'form': form, 'department': department})
