from commanddesk.models import Employee


def get_employees(company):
    """Gets all employees in a company"""
    employees = Employee.objects.filter(company=company)
    return employees
