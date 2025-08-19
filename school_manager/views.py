from django.shortcuts import render
from commanddesk.decorators import custom_login_required, business_account_required

def index(request):
    return render(request, 'school/index.html')


@custom_login_required
@business_account_required
def dashboard(request):
    """Render the school dashboard."""
    return render(request, 'school/dashboard.html')
