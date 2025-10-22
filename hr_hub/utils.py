from commanddesk.models import Employee


def get_employees(business):
    """Gets all employees in a business"""
    employees = Employee.objects.filter(business=business)
    return employees
