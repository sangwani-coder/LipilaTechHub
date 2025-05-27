from django.shortcuts import render

# School Manager Views
def sm_dashboard_view(request):
    """Render the school dashboard."""
    return render(request, 'sm/dashboard.html')
