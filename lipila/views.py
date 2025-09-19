from commanddesk.decorators import custom_login_required
from django.shortcuts import render, redirect
from django.conf import settings
from django.db import models
from django.contrib import messages
from django.utils import timezone
from commanddesk.decorators import custom_login_required
from django.contrib.contenttypes.models import ContentType
from lipila.utils import get_business_profile
from django.contrib.auth import get_user_model
User = get_user_model()
now = timezone.localtime(timezone.now())

# Define your API endpoints
STATUS_URL = settings.LIPILA_STATUS_CALLBACK

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import ZpayUser, Collection
from .forms import ZpayUserForm, ZpayUserLoginForm, CollectionForm


# ---- ZpayUser CRUD ----
def user_list(request):
    users = ZpayUser.objects.all()
    return render(request, "zpay/user_list.html", {"users": users})


def user_add(request):
    if request.method == "POST":
        form = ZpayUserForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "User added successfully!")
            return redirect("zpay:user_list")
    else:
        form = ZpayUserForm(business_profile=get_business_profile(request.user))
    return render(request, "zpay/user_form.html", {"form": form})


def user_edit(request, pk):
    user = get_object_or_404(ZpayUser, pk=pk)
    if request.method == "POST":
        form = ZpayUserForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "User updated successfully!")
            return redirect("zpay:user_list")
    else:
        form = ZpayUserForm(instance=user)
    return render(request, "zpay/user_form.html", {"form": form})


def user_delete(request, pk):
    user = get_object_or_404(ZpayUser, pk=pk)
    if request.method == "POST":
        user.delete()
        messages.success(request, "User deleted successfully!")
        return redirect("zpay:user_list")
    return render(request, "zpay/user_confirm_delete.html", {"user": user})


# ---- ZpayUser Login for Collection ----
def zpay_login(request):
    if request.method == "POST":
        form = ZpayUserLoginForm(request.POST)
        if form.is_valid():
            login_id = form.cleaned_data["login_id"]
            password = form.cleaned_data["password"]
            try:
                zpay_user = ZpayUser.objects.get(login_id=login_id, password=password)
                request.session["zpay_user_id"] = zpay_user.pk
                request.session["shift_start"] = timezone.now().isoformat()
                messages.success(request, f"Welcome {zpay_user.employee.get_full_name}!")
                return redirect("zpay:collection_pos")
            except ZpayUser.DoesNotExist:
                messages.error(request, "Invalid login ID or password")
    else:
        form = ZpayUserLoginForm()
    return render(request, "zpay/zpay_login.html", {"form": form})

def end_shift(request):
    request.session.pop("zpay_user_id", None)
    request.session.pop("shift_start", None)
    messages.info(request, "Shift ended. You have been logged out.")
    return redirect("zpay:zpay_login")

# ---- Collection POS ----
def collection_pos(request):
    if request.user.user_type =='admin':
        zpay_user = get_object_or_404(ZpayUser, pk=request.user.id)
    else:
        zpay_user_id = request.session.get("zpay_user_id")
        if not zpay_user_id:
            return redirect("zpay:zpay_login")

        zpay_user = get_object_or_404(ZpayUser, pk=zpay_user_id)
    from django.utils.dateparse import parse_datetime

    shift_start = request.session.get("shift_start")
    if shift_start:
        shift_start = parse_datetime(shift_start)

    if request.method == "POST":
        form = CollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.user = zpay_user
            collection.transaction_id = f"TXN{zpay_user.pk}{Collection.objects.count()+1}"  # Simple txn id
            collection.save()
            messages.success(request, "Payment request created successfully!")
            return redirect("zpay:collection_pos")
    else:
        form = CollectionForm()
        
    collections = zpay_user.collections.order_by("-created_on")
    return render(request, "zpay/collection_pos.html", {
        "form": form,
        "collections": collections,
        "zpay_user": zpay_user,
        "shift_start": shift_start,
        })
    
def user_collections(request):
    zpay_user_id = request.session.get("zpay_user_id")
    if not zpay_user_id:
        return redirect("zpay:zpay_login")

    zpay_user = get_object_or_404(ZpayUser, pk=zpay_user_id)
    collections = zpay_user.collections.order_by("-created_on")
    return render(request, "zpay/collections.html", {"collections": collections, "zpay_user": zpay_user})

@custom_login_required
def dashboard_view(request):
    # Calculate total collections for today
    today = timezone.localtime(timezone.now()).date()
    zpay_profile = ContentType.objects.get_for_model(request.user)
    
    user_collections = Collection.objects.filter(
        created_on__date=today,
        status='successful',
        user=zpay_profile,
        object_id=request.user.id,
    )
    total_collections = user_collections.count()
    # Aggregate total amount collected today
    total_amount = user_collections.aggregate(total_amount=models.Sum('amount'))['total_amount'] or 0
    # Aggregate total amount collected all time
    all_collections = Collection.objects.filter(
        user=zpay_profile,
        status='successful')
    total_amount_all_time = all_collections.aggregate(
            total_amount=models.Sum('amount'))['total_amount'] or 0
    collections = all_collections.order_by("-created_on")[:5]
    context = {
        "total_collections": total_collections,
        "total_amount": total_amount,
        "total_amount_all_time": total_amount_all_time,
        "collections": collections,
    }
    
    return render(request, "lipila/admin/dashboard.html", context)


def terms_view(request):
    return render(request, "lipila/info/terms.html")


def privacy_policy_view(request):
    return render(request, "lipila/info/privacy.html")

def cookie_policy_view(request):
    return render(request, "lipila/info/cookies.html")
