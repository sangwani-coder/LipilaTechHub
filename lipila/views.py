from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.conf import settings
from django.contrib import messages
from django.utils import timezone
from django.conf import settings

cache = settings.REDIS_CLIENT
from commanddesk.decorators import custom_login_required
from .utils import get_business_profile, update_transaction_status
User = get_user_model()
now = timezone.localtime(timezone.now())

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK
from .forms import CollectionForm


# ---- Collection POS ----
def collection_pos(request):
    if request.method == "POST":
        form = CollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.business = get_business_profile(request.user)
            collection.save()
            messages.success(request, "Payment request created successfully!")
            return redirect("lipila:collection_pos")
    else:
        form = CollectionForm()
        
    return render(request, "lipila/collection_pos.html", {"form": form,})


@custom_login_required
def dashboard_view(request):
        
    context = {
    }
    
    return render(request, "lipila/dashboard.html", context)
