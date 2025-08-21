from django.shortcuts import render
from commanddesk.decorators import custom_login_required, business_account_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from lipila.utils import get_business_profile
import datetime
from .models import (
    SchoolProfile,
    AcademicSession,
    Term, ClassLevel,
    Student, Teacher,
    Attendance, Fee, Subject)
from .forms import (SchoolProfileForm, AcademicSessionForm,
                    TermForm, ClassLevelForm, FeeForm, SubjectForm)


# --- Fee Views ---
def subject_list(request):
    subjects = Subject.objects.select_related("school").prefetch_related("class_levels").all()
    return render(request, "academics/subject_list.html", {"subjects": subjects})


@custom_login_required
def subject_create(request):
    if request.method == "POST":
        form = SubjectForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Subject created successfully.")
            return redirect("school:subject_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = SubjectForm( business_profile=get_business_profile(request.user))
    return render(request, "academics/subject_form.html", {"form": form, "title": "Create Subject"})


@custom_login_required
def subject_update(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == "POST":
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            form.save()
            messages.success(request, "Subject updated successfully.")
            return redirect("school:subject_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = SubjectForm(instance=subject)
    return render(request, "academics/subject_form.html", {"form": form, "title": "Edit Fee"})


# --- Fee Views ---
def fee_list(request):
    fees = Fee.objects.select_related("term").prefetch_related("class_levels").all()
    return render(request, "fees/fee_list.html", {"fees": fees})


@custom_login_required
def fee_create(request):
    if request.method == "POST":
        form = FeeForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Fee created successfully.")
            return redirect("school:fee_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FeeForm( business_profile=get_business_profile(request.user))
    return render(request, "fees/fee_form.html", {"form": form, "title": "Create Fee"})


@custom_login_required
def fee_update(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    if request.method == "POST":
        form = FeeForm(request.POST, instance=fee)
        if form.is_valid():
            form.save()
            messages.success(request, "Fee updated successfully.")
            return redirect("school:fee_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FeeForm(instance=fee)
    return render(request, "fees/fee_form.html", {"form": form, "title": "Edit Fee"})


# --- Academic Session Views ---
@custom_login_required
def session_list(request):
    sessions = AcademicSession.objects.select_related('school').all()
    return render(request, "academics/session_list.html", {"sessions": sessions})


@custom_login_required
def session_create(request):
    if request.method == "POST":
        form = AcademicSessionForm(
            request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Academic session created successfully.")
            return redirect("school:session_list")
    else:
        form = AcademicSessionForm(
            business_profile=get_business_profile(request.user))
    return render(request, "academics/session_form.html", {"form": form, "title": "Create Session"})


@custom_login_required
def session_update(request, pk):
    session = get_object_or_404(AcademicSession, pk=pk)
    if request.method == "POST":
        form = AcademicSessionForm(
            request.POST, instance=session, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Academic session updated successfully.")
            return redirect("school:session_list")
    else:
        form = AcademicSessionForm(
            instance=session, business_profile=get_business_profile(request.user))
    return render(request, "academics/session_form.html", {"form": form, "title": "Edit Session"})


# --- Term Views ---
def term_list(request):
    terms = Term.objects.select_related('session').all()
    return render(request, "academics/term_list.html", {"terms": terms})


def term_create(request):
    if request.method == "POST":
        form = TermForm(
            request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Term created successfully.")
            return redirect("school:term_list")
    else:
        form = TermForm(business_profile=get_business_profile(request.user))
    return render(request, "academics/term_form.html", {"form": form, "title": "Create Term"})


@custom_login_required
def term_update(request, pk):
    term = get_object_or_404(Term, pk=pk)
    if request.method == "POST":
        form = TermForm(request.POST, instance=term,
                        business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Term updated successfully.")
            return redirect("school:term_list")
    else:
        form = TermForm(
            instance=term, business_profile=get_business_profile(request.user))
    return render(request, "academics/term_form.html", {"form": form, "title": "Edit Term"})


# --- Class Level Views ---
def classlevel_list(request):
    classes = ClassLevel.objects.select_related(
        'school', 'class_teacher').all()
    return render(request, "academics/classlevel_list.html", {"classes": classes})


def classlevel_create(request):
    if request.method == "POST":
        form = ClassLevelForm(
            request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Class level created successfully.")
            return redirect("school:classlevel_list")
    else:
        form = ClassLevelForm(
            business_profile=get_business_profile(request.user))
    return render(request, "academics/classlevel_form.html", {"form": form, "title": "Create Class Level"})


def classlevel_update(request, pk):
    classlevel = get_object_or_404(ClassLevel, pk=pk)
    if request.method == "POST":
        form = ClassLevelForm(request.POST, instance=classlevel,
                              business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Class level updated successfully.")
            return redirect("school:classlevel_list")
    else:
        form = ClassLevelForm(
            instance=classlevel, business_profile=get_business_profile(request.user))
    return render(request, "academics/classlevel_form.html", {"form": form, "title": "Edit Class Level"})


@custom_login_required
@business_account_required
def school_profile_update(request, pk):
    # Check if user admin
    if request.user.user_type != 'admin':
        messages.error(
            request, "You do not have permission to access this page.")
        return redirect('school:dashboard')

    business_profile = get_business_profile(request.user)
    profile = SchoolProfile.objects.filter(pk=pk).first()

    # Check if the user has permission to edit this school profile
    if profile.owner != business_profile:
        messages.error(
            request, "You do not have permission to edit this school profile.")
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
    school_profile = SchoolProfile.objects.filter(
        owner=business_profile).first()

    # Check if users business has a school profile
    if business_profile.category != 'education':
        messages.error(
            request, "Your business profile is not categorized as an educational institution.")
        return redirect('lbs:dashboard')

    if not school_profile:
        # If no profile exists, create a new one
        school_profile = SchoolProfile.objects.create(
            owner=business_profile, name=business_profile.name)

    request.session['school_profile_id'] = school_profile.id
    # set school term and session if its current
    current_session = AcademicSession.objects.filter(
        school=school_profile, is_current=True).first()
    if current_session:
        request.session['school_session'] = current_session.name
        current_term = Term.objects.filter(
            session=current_session, is_current=True).first()
        if current_term:
            request.session['school_term'] = current_term.name.upper()
        else:
            request.session['school_term'] = None
    else:
        request.session['school_session'] = None
        request.session['school_term'] = None

    # Get todays attendance with status present and late
    today = datetime.date.today()
    attendance_today = Attendance.objects.filter(
        date=today, status__in=['present', 'late']).count()

    # Get total classes, students, and teachers
    total_classes = ClassLevel.objects.filter(school=school_profile).count()
    total_students = Student.objects.filter(
        class_level__school=school_profile).count()
    total_teachers = Teacher.objects.filter(school=school_profile).count()
    request.session['primary_currency'] = school_profile.currency
    context = {
        'attendance_today': attendance_today,
        'total_classes': total_classes,
        'total_students': total_students,
        'total_teachers': total_teachers,
    }
    # Render the dashboard template with the school profile
    return render(request, 'school/dashboard.html', context)
