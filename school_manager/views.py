from django.shortcuts import render
from commanddesk.decorators import custom_login_required, business_account_required

def index(request):
    return render(request, 'school/index.html')


# School Manager Views
@custom_login_required
@business_account_required
def admin_dashboard(request):
    """Render the school dashboard."""
    return render(request, 'sm/dashboard.html')
