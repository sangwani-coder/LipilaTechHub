from django.shortcuts import render
from commanddesk.decorators import custom_login_required, business_account_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import SchoolProfile
from .forms import SchoolProfileForm
from lipila.utils import get_business_profile

@custom_login_required
@business_account_required
def school_profile_update(request, pk):
    # Check if user admin
    if request.user.user_type != 'admin':
        messages.error(request, "You do not have permission to access this page.")
        return redirect('school:dashboard')
    
    business_profile = get_business_profile(request.user)
    profile = SchoolProfile.objects.filter(pk=pk).first()
    
        
    # Check if the user has permission to edit this school profile
    if profile.owner != business_profile:
        messages.error(request, "You do not have permission to edit this school profile.")
        return redirect('school:dashboard')

    # Check if the user is trying to update their own profile
    if request.user != profile.owner.owner:
        messages.error(request, "You can only update your own school profile.")
        return redirect('school:dashboard')

    # Handle form submission
    if request.method == "POST":
        form = SchoolProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "School profile updated successfully.")
            return redirect("school:school_profile_update", pk=profile.pk)
        else:
            messages.error(request, "Please correct the errors in form.")
    else:
        form = SchoolProfileForm(instance=profile)

    return render(request, "school/school_profile.html", {"form": form, "profile": profile})


def index(request):
    return render(request, 'school/index.html')


@custom_login_required
@business_account_required
def dashboard(request):
    """Render the school dashboard."""
    
    # Fetch the school profile for the logged-in user
    business_profile = get_business_profile(request.user)
    school_profile = SchoolProfile.objects.filter(owner=business_profile).first()

    # Check if users business has a school profile
    if business_profile.category != 'education':
        messages.error(request, "Your business profile is not categorized as an educational institution.")
        return redirect('lbs:dashboard')

    if not school_profile:
        # If no profile exists, create a new one
        school_profile = SchoolProfile.objects.create(owner=business_profile, name=business_profile.name)

    request.session['school_profile_id'] = school_profile.id
    return render(request, 'school/dashboard.html')
