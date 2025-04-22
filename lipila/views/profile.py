from commanddesk.decorators import custom_login_required
from django.contrib import messages
from django.shortcuts import redirect, render

# Custom modules
from lipila.models import KYCData
from lipila.forms import UserEditForm, KYCEditForm, BusinesseForm
from commanddesk.models import Businesse
from lipila.utils import get_user_business

@custom_login_required
def profile_preview(request):
    profile = request.user
    business = get_user_business(profile)
    try:
        kyc_data = KYCData.objects.get(user=profile)
    except KYCData.DoesNotExist:
        kyc_data = (
            KYCData.objects.create(
            user=request.user
        ))
    if kyc_data.is_verified == False:
        messages.info(request, "Your profile is not verified. Please update your profile.")
    context = {
        'profile': profile,
        'kyc_data': kyc_data,
        'unique_id': business.unique_id if business else None,
    }
    return render(request, 'profile/profile_preview.html', context)


def business_profile_preview(request, unique_id):
    business = Businesse.objects.get(unique_id=unique_id)
    context = {
        'business_profile': business,
    }
    return render(request, 'profile/profile_preview_business.html', context)


def profile_edit(request):
    user = request.user
    try:
        kyc_data = user.kyc_data  # Access the OneToOne relationship
    except KYCData.DoesNotExist:
        kyc_data = KYCData.objects.create(user=user)  # Create if missing

    business = get_user_business(user)
    
   
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=user)
        kyc_form = KYCEditForm(request.POST, request.FILES, instance=kyc_data)
        
        if user_form.is_valid() and kyc_form.is_valid():
            user_form.save()
            kyc_form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('lipila:profile')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        user_form = UserEditForm(instance=user)
        kyc_form = KYCEditForm(instance=kyc_data)
       
    context = {
        'unique_id': business.unique_id if business else None,
        'user_form': user_form,
        'kyc_form': kyc_form,
        'is_owner': True,
    }
    return render(request, 'profile/profile_edit.html', context)


@custom_login_required
def business_profile_edit(request):
    user = request.user
    business = Businesse.objects.get(owner=user)
   
    if request.method == 'POST':
        business_form = BusinesseForm(request.POST, instance=business)

        if business_form.is_valid():
            business_form.save()
            messages.success(request, "Business Profile updated successfully.")
            return redirect('lipila:business_profile_preview', unique_id=business.unique_id)
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        business_form =BusinesseForm(instance=business)

    context = {
        'form': business_form,
        'business': business,
    }
    return render(request, 'profile/profile_edit_business.html', context)