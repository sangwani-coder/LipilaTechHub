from django.shortcuts import render
from commanddesk.decorators import custom_login_required, business_account_required


# School Manager Views
@custom_login_required
@business_account_required
def sm_dashboard_view(request):
    """Render the school dashboard."""
    return render(request, 'sm/dashboard.html')
