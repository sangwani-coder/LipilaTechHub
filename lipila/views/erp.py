from django.shortcuts import (
    render, redirect, get_object_or_404,
    get_list_or_404
)
from django.contrib import messages

from commanddesk.decorators import custom_login_required
from commanddesk.models import Department, Employee
from lipila.utils import get_user_business
from lipila.forms import (
    EmployeeForm, DepartmentCreateForm, EmployeeQuickCreateForm)

# HR Manager Views
@custom_login_required
def hr_dashboard_view(request):
    """
    Renders the HR dashboard.
    """
    return render(request, 'lipila/hr/dashboard.html')

# Employee Management Views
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
