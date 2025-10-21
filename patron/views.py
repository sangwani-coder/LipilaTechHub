from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils import timezone
from lipila.utils import total_payments, get_business_profile
now = timezone.localtime(timezone.now())

User = get_user_model()

def index(request):
    context = {
        "show_feature":True,"year":2025
    }
    return render(request, 'patron/index.html', context)

def dashboard(request):
    request.session["last_login"] = now.strftime("%Y-%m-%d %H:%M:%S")
    user = request.user
    business = get_business_profile(request.user)

    if business:
        return redirect(reverse("console"))
    
    return render(request, "patron/dashboard.html")