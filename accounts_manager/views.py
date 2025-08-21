
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.urls import reverse, reverse_lazy
from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.core.mail import send_mail
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import render, redirect
from django.contrib.auth.views import (
    PasswordResetView, 
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView
)
from commanddesk.models import Businesse
from commanddesk.decorators import custom_login_required
from .forms import (UserRegistrationForm, BusinessSignupForm,
                          UserEditForm, KYCEditForm, BusinesseForm)
from lipila.models import UserPayLaterAccount, KYCData
from lipila.tokens import business_activation_token
from lipila.utils import get_business_profile
from django.http import JsonResponse
from zambia_geo.utils import get_city_choices
from django.contrib.auth import get_user_model
User = get_user_model()


def load_cities(request):
    province = request.GET.get('province')
    if province:
        cities = get_city_choices(province)
        return JsonResponse({'cities': cities})
    return JsonResponse({'cities': []})

@custom_login_required
def profile_preview(request):
    profile = request.user
    business = get_business_profile(profile)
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

@custom_login_required
def business_profile_preview(request, unique_id):
    business = Businesse.objects.get(unique_id=unique_id)
    context = {
        'business_profile': business,
    }
    return render(request, 'profile/profile_preview_business.html', context)

@custom_login_required
def profile_edit(request):
    user = request.user
    try:
        kyc_data = user.kyc_data  # Access the OneToOne relationship
    except KYCData.DoesNotExist:
        kyc_data = KYCData.objects.create(user=user)  # Create if missing

    business = get_business_profile(user)
    
   
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=user)
        kyc_form = KYCEditForm(request.POST, request.FILES, instance=kyc_data)
        
        if user_form.is_valid() and kyc_form.is_valid():
            user_form.save()
            kyc_form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('accounts:profile_edit')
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
        business_form = BusinesseForm(request.POST, request.FILES, instance=business)

        if business_form.is_valid():
            business_form.save()
            messages.success(request, "Business Profile updated successfully.")
            return redirect('accounts:business_profile_edit')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        business_form =BusinesseForm(instance=business)

    context = {
        'form': business_form,
        'business': business,
    }
    return render(request, 'profile/profile_edit_business.html', context)


def register_patron(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST, user_type='patron')
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            UserPayLaterAccount.objects.create(user=user, credit_limit=0)
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("patron:dashboard", user=request.user)
        else:
            messages.error(request, form.errors)
            form = UserRegistrationForm(user_type='patron')
            return render(request, "accounts/register_patron.html", {"form": form})
    else:
        form = UserRegistrationForm(user_type='patron')
    return render(request, "accounts/register_patron.html", {"form": form})
 

def register_account_admin(request):
    if request.user.is_authenticated:
        user_business = get_business_profile(request.user)
        if user_business:
            messages.error(request, "You already have a business account. Please contact support if you need assistance.")
            return redirect("lbs:dashboard")
        return redirect("accounts:register_business")

    if request.method == "POST":
        form = UserRegistrationForm(request.POST, user_type='admin')
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.role = 'admin'
            user.save()
            messages.success(request, "Admin account created successfully. Please register your business next.")
            # Automatically log in the user after registration
            user.refresh_from_db()  # Refresh the user instance to get the latest data
            user = authenticate(username=user.username, password=form.cleaned_data["password"])
            if user is None:
                messages.error(request, "Authentication failed. Please try again.")
                return redirect("accounts:register_account_admin")
            # Log the user in
            login(request, user)
            return redirect("accounts:register_business")
        else:
            messages.error(request, form.errors)
            form = UserRegistrationForm(user_type='admin')
            return render(request, "accounts/register_account_admin.html", {"form": form})
    else:
        form = UserRegistrationForm(user_type='admin')
    return render(request, "accounts/register_account_admin.html", {"form": form})

@custom_login_required
def register_business(request):
    user_business = get_business_profile(request.user)
    if user_business:
        messages.error(request, "You already have a business account. Please contact support if you need assistance.")
        return redirect("lbs:dashboard")
    if request.method == "POST":
        form = BusinessSignupForm(request.POST)
        if form.is_valid():
            business = form.save(commit=False)
            business.owner = request.user
            business.save()

            # Send confirmation email
            current_site = get_current_site(request)
            subject = "Activate Your Business Account"
            message = f"""
                Hi {business.owner.username},
                Please click or copy and open the link below to activate your business LBS business account:
                https://lbs.lipila.tech{reverse('accounts:activate_business', args=[
                    urlsafe_base64_encode(force_bytes(business.pk)),
                    business_activation_token.make_token(business)
                ])}
                """
            send_mail(subject, message, "noreply@lbs.lipila.tech", [business.owner.email])

            messages.success(request, "Business account created. Please check your email to activate it.")
            return redirect("lbs:dashboard")
    else:
        form = BusinessSignupForm()
    return render(request, "accounts/register_business.html", {"form": form})


def activate_business(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        business = Businesse.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Businesse.DoesNotExist):
        business = None

    if business is not None and business_activation_token.check_token(business, token):
        business.is_active = True
        business.save()
        messages.success(request, "Your business account has been activated!")
    else:
        messages.error(request, "Invalid activation link.")

    return redirect("lbs:dashboard")


def login_view(request):
    if request.user.is_authenticated:
        # If the user is already authenticated, redirect to the dashboard
        return redirect("lbs:dashboard")
    
    # If the user is not authenticated, proceed with the login process
    next_url = request.GET.get("next", reverse("lbs:dashboard"))

    if request.method == "POST":
        username_or_email = request.POST.get("username_or_email")
        password = request.POST.get("password")

        # Try authenticating with username or email
        user = authenticate(request, username=username_or_email, password=password)

        if user is None:
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            # Determine redirection based on user type
            try:
                Businesse.objects.get(owner=user)
                success_url = request.build_absolute_uri(reverse("lbs:dashboard"))
                messages.success(request, "Successfully logged in. Welcome to LBS.")
            except Businesse.DoesNotExist:
                success_url = request.build_absolute_uri(
                    reverse("patron:dashboard", kwargs={"user": user.username})
                )

            # If request is AJAX, return JSON
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success_url': success_url, 'success': True})

            # Otherwise, do a normal redirect (for non-AJAX requests)
            return redirect(success_url)

        else:
            messages.error(request, "Invalid credentials. Please try again.")
            fail_url = request.build_absolute_uri(reverse("accounts:login"))

            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'fail_url': fail_url, 'success': False})

            return redirect("accounts:login")

    return render(request, "accounts/login.html", {"next": next_url})


def logout_view(request):
    # Logout the user and redirect to the login page
    logout(request)
    return redirect(reverse("accounts:login"))


def change_password(request):
    """
    Handle the password change process.
    """
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            # Keep the user logged in after password change
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('lbs:dashboard')  # Or wherever you want to redirect
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form})
    

class CustomPasswordResetView(PasswordResetView):
    template_name = 'accounts/forgot_password.html'
    email_template_name = 'accounts/password_reset_email.html'
    subject_template_name = 'accounts/password_reset_subject.txt'
    success_url = reverse_lazy('password_reset_done')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Override the default domain and protocol
        context['domain'] = 'lbs.lipila.tech'
        context['protocol'] = 'https'      
        return context

class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('password_reset_complete')

class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'