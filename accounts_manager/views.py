
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.urls import reverse, reverse_lazy
from django.contrib import messages
from django.contrib.auth import login, authenticate, get_user_model
from django.core.mail import send_mail
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import (
    PasswordResetView, 
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView
)
from .tokens import business_activation_token
from .forms import (UserRegistrationForm, BusinessSignupForm,
                    UserEditForm, BusinessEditForm)
from commanddesk.models import Business
from commanddesk.decorators import custom_login_required
from lipila.utils import get_business_profile
from zambia_geo.utils import get_city_choices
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
        kyc_data = User.objects.get(user=profile)
    except User.DoesNotExist:
        kyc_data = (
            User.objects.create(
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
    business = Business.objects.get(unique_id=unique_id)
    context = {
        'business_profile': business,
    }
    return render(request, 'profile/profile_preview_business.html', context)

@custom_login_required
def profile_edit(request):
    user = request.user
    try:
        kyc_data = user.kyc_data  # Access the OneToOne relationship
    except User.DoesNotExist:
        kyc_data = User.objects.create(user=user)  # Create if missing

    business = get_business_profile(user)
    
   
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, request.FILES, instance=user)
        
        if user_form.is_valid():
            user_form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('accounts:profile_edit')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        user_form = UserEditForm(instance=user)
       
    context = {
        'unique_id': business.unique_id if business else None,
        'user_form': user_form,
        'is_owner': True,
    }
    return render(request, 'profile/profile_edit.html', context)


@custom_login_required
def business_profile_edit(request):
    user = request.user
    business = Business.objects.get(admin=user)
   
    if request.method == 'POST':
        business_form = BusinessEditForm(request.POST, request.FILES, instance=business)

        if business_form.is_valid():
            business_form.save()
            messages.success(request, "Business Profile updated successfully.")
            return redirect('accounts:business_profile_edit')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        business_form =BusinessEditForm(instance=business)

    context = {
        'form': business_form,
        'business': business,
    }
    return render(request, 'profile/profile_edit_business.html', context)


def register_patron(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST, role='patron')
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password1"])
            user.save()
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("patron:dashboard")
        else:
            messages.error(request, form.errors)
            form = UserRegistrationForm(role='patron')
            return render(request, "accounts/register_patron.html", {"form": form})
    else:
        form = UserRegistrationForm(role='patron')
    return render(request, "accounts/register_patron.html", {"form": form})
 

def register_account_admin(request):
    if request.user.is_authenticated:
        user_business = get_business_profile(request.user)
        if user_business:
            messages.error(request, "You already have a business account. Please contact support if you need assistance.")
            return redirect("console")
        return redirect("accounts:register_business")

    if request.method == "POST":
        form = UserRegistrationForm(request.POST, role='admin')
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password1"])
            user.save()
            messages.success(request, "Admin account created successfully. Please register your business next.")
            # Automatically log in the user after registration
            user.refresh_from_db()  # Refresh the user instance to get the latest data
            user = authenticate(username=user.email, password=form.cleaned_data["password1"])
            if user is None:
                messages.error(request, "Authentication failed. Please try again.")
                return redirect("accounts:register_account_admin")
            # Log the user in
            login(request, user)
            return redirect("accounts:register_business")
        else:
            print(form.errors)
            messages.error(request, form.errors)
            form = UserRegistrationForm(role='admin')
            return render(request, "accounts/register_account_admin.html", {"form": form})
    else:
        form = UserRegistrationForm(role='admin')
    return render(request, "accounts/register_account_admin.html", {"form": form})

@custom_login_required
def register_business(request):
    user_business = get_business_profile(request.user)
    if user_business:
        messages.error(request, "You already have a business account. Please contact support if you need assistance.")
        return redirect("console")
    if request.method == "POST":
        form = BusinessSignupForm(request.POST)
        if form.is_valid():
            business = form.save(commit=False)
            business.admin = request.user
            business.save()

            # Send confirmation email
            current_site = get_current_site(request)
            subject = "Activate Your Business Account"
            message = f"""
                Hi {business.admin.email},
                Please click or copy and open the link below to activate your business LBS business account:
                https://lbs.lipila.tech{reverse('accounts:activate_business', args=[
                    urlsafe_base64_encode(force_bytes(business.pk)),
                    business_activation_token.make_token(business)
                ])}
                """
            send_mail(subject, message, "noreply@lbs.lipila.tech", [business.admin.email])

            messages.success(request, "Business account created. Please check your email to activate it.")
            return redirect("console")
        else:
            print('Error', form.errors)
            messages.error(request, form.errors)
            form = BusinessSignupForm()
            return render(request, "accounts/register_business.html", {"form": form})
    else:
        form = BusinessSignupForm()
    return render(request, "accounts/register_business.html", {"form": form})


def activate_business(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        business = Business.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Business.DoesNotExist):
        business = None

    if business is not None and business_activation_token.check_token(business, token):
        business.is_active = True
        business.save()
        messages.success(request, "Your business account has been activated!")
    else:
        messages.error(request, "Invalid activation link.")

    return redirect("console")


def login_view(request):
    if request.user.is_authenticated:
        # If the user is already authenticated, redirect to the dashboard
        return redirect("console")
    
    # If the user is not authenticated, proceed with the login process
    next_url = request.GET.get("next", reverse("console"))

    if request.method == "POST":
        username_or_email = request.POST.get("username_or_email")
        password = request.POST.get("password")

        # Try authenticating with username or email
        user = authenticate(request, username=username_or_email, password=password)

        if user is None:
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_obj.email, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            # Determine redirection based on user role
            success_url = ''
            if user.role == 'admin':
                success_url = request.build_absolute_uri(reverse("console"))
                messages.success(request, "Successfully logged in. Welcome to LBS.")
            elif user.role == 'creator' or user.role == 'patron':
                success_url = request.build_absolute_uri(reverse("patron:dashboard"))
                messages.success(request, "Successfully logged in. Welcome to LBS Patron.")
            elif user.role == 'teacher' or user.role == 'student' or user.role == 'guardian':
                success_url = request.build_absolute_uri(reverse("skoolbit:role_selection"))
                messages.success(request, "Successfully logged in. Welcome to Skoolbit.")
            elif user.role == 'client':
                success_url = request.build_absolute_uri(reverse("lipila:dashboard"))
                messages.success(request, "Successfully logged in. Welcome to Lipila.")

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
            return redirect('console')  # Or wherever you want to redirect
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