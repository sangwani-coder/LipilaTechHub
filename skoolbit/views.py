from django import template
from django.shortcuts import render
from commanddesk.decorators import (
    custom_login_required, business_account_required, school_account_required,
    teacher_profile_required)
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib import messages
from lipila.utils import get_business_profile
import datetime
from django.contrib.auth import get_user_model

User = get_user_model()
from .models import (
    SchoolProfile,
    AcademicSession,
    Term, ClassLevel, Pupil, Event,
    Student, Teacher, SchoolProfile,
    Attendance, Fee, Subject)
from .forms import (SchoolProfileForm, AcademicSessionForm,
                    TermForm, ClassLevelForm, FeeForm, PupilForm,
                    SubjectForm)
from .forms import (
    SchoolUserCreateForm, SchoolUserEditForm, TeacherCreateForm,
    TeacherUpdateForm, StudentCreateForm,
    StudentUpdateForm, EventForm)
from .utils import get_user_school, set_school_session


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Event, SchoolProfile
from .forms import EventForm

@custom_login_required
def event_list(request):
    school = get_user_school(request.user)
    events = Event.objects.filter(school=school)
    return render(request, "skoolbit/events/event_list.html", {"school": school, "events": events})

@custom_login_required
def event_create(request):
    school = get_user_school(request.user)
    if request.method == "POST":
        form = EventForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            event = form.save(commit=False)
            event.school = school
            event.save()
            form.save_m2m()
            messages.success(request, "Event created successfully.")
            return redirect("skoolbit:event_list")
    else:
        form = EventForm(business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/events/event_form.html", {"form": form, "school": school})

@custom_login_required
def event_update(request, pk):
    event = get_object_or_404(Event, pk=pk, school__business=get_business_profile(request.user))
    if request.method == "POST":
        form = EventForm(request.POST, instance=event, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Event updated successfully.")
            return redirect("skoolbit:event_list")
    else:
        form = EventForm(instance=event, business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/events/event_form.html", {"form": form, "event": event})

@custom_login_required
def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk, school__business=get_business_profile(request.user))
    if request.method == "POST":
        event.delete()
        messages.success(request, "Event deleted successfully.")
        return redirect("skoolbit:event_list")
    return render(request, "skoolbit/events/event_confirm_delete.html", {"event": event})


@custom_login_required
def teacher_list(request):
    school = get_user_school(request.user)
    teachers = Teacher.objects.filter(school=school).select_related('user')
    return render(request, "skoolbit/teachers/teacher_list.html", {"teachers": teachers})

@custom_login_required
def teacher_create(request):
    if request.method == "POST":
        form = TeacherCreateForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            teacher = form.save(commit=False)
            teacher.school = get_user_school(request.user)
            teacher.save()
            form.save_m2m()  # save subjects
            messages.success(request, "Teacher added successfully!")
            return redirect("skoolbit:teacher_list")
    else:
        form = TeacherCreateForm(business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/teachers/teacher_form.html", {"form": form})

@custom_login_required
def teacher_update(request, pk):
    school = get_user_school(request.user)
    teacher = get_object_or_404(Teacher, pk=pk, school=school)
    if request.method == "POST":
        form = TeacherUpdateForm(request.POST, instance=teacher, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Teacher updated successfully!")
            return redirect("skoolbit:teacher_list")
    else:
        form = TeacherUpdateForm(instance=teacher, business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/teachers/teacher_form.html", {"form": form})

def teacher_detail(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    tr_user_profile = User.objects.filter(pk=teacher.user.pk).first()
    # classes where this teacher is the class teacher
    classes = ClassLevel.objects.filter(class_teacher=tr_user_profile)

    # subjects directly linked to teacher
    subjects = teacher.subjects.all()
    
    subject_classes = ClassLevel.objects.filter(subject_teachers=tr_user_profile).distinct()
    
    return render(request, "skoolbit/teachers/teacher_detail.html", {
        "teacher": teacher,
        "classes": classes,
        "subjects": subjects,
        "subject_classes": subject_classes
    })

@custom_login_required
def teacher_delete(request, pk):
    school = get_user_school(request.user)
    teacher = get_object_or_404(Teacher, pk=pk, school=school)
    if request.method == "POST":
        teacher.delete()
        messages.success(request, "Teacher deleted successfully!")
        return redirect("skoolbit:teacher_list")
    return render(request, "skoolbit/teachers/teacher_confirm_delete.html", {"teacher": teacher})


def user_list(request):
    business = get_business_profile(request.user)
    # Check if the user has a business profile
    if not business:
        messages.error(request, "You do not have permission to access this page.")
        return redirect('console')
    users = User.objects.filter(role__in=["admin", "teacher", "guardian", "sponsor", "staff", "student"], business=business)
    return render(request, "skoolbit/users/user_list.html", {"users": users})

def user_detail(request, pk):
    business = get_business_profile(request.user)
    user = get_object_or_404(User, pk=pk, role__in=["admin", "teacher", "guardian","sponsor", "staff", "student"], business=business)
    return render(request, "skoolbit/users/user_detail.html", {"user": user})

def user_create(request):
    if request.method == "POST":
        form = SchoolUserCreateForm(request.POST, request.FILES, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "User created successfully.")
            return redirect("skoolbit:user_list")
    else:
        form = SchoolUserCreateForm(business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/users/user_form.html", {"form": form})

def user_update(request, pk):
    user = get_object_or_404(User, pk=pk, role__in=["admin", "teacher", "guardian","sponsor", "staff", "student"])
    if request.method == "POST":
        form = SchoolUserEditForm(request.POST, request.FILES, instance=user, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "User updated successfully.")
            return redirect("skoolbit:user_list")
    else:
        form = SchoolUserEditForm(instance=user, business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/users/user_form.html", {"form": form})

def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk, role__in=["admin", "teacher", "guardian","sponsor", "staff"])
    if request.method == "POST":
        user.delete()
        messages.success(request, "User deleted successfully.")
        return redirect("skoolbit:user_list")
    return render(request, "skoolbit/users/user_confirm_delete.html", {"user": user})


def student_list(request):
    school = get_user_school(request.user)
    try:
        is_tertiary = request.session['is_tertiary']
    except KeyError:
        set_school_session(request, school)
        is_tertiary = request.session['is_tertiary']
    if is_tertiary:
        students = Student.objects.filter(class_level__school=school).select_related("user", "class_level", "sponsor")
        template = "skoolbit/students/student_list.html"
    else:
        students = Pupil.objects.filter(class_level__school=school).select_related("class_level", "guardian")
        template = "skoolbit/pupils/pupil_list.html"
    return render(request, template, {"students": students})

@custom_login_required
def student_detail(request, pk):
    if request.session.get('is_tertiary'):
        student = get_object_or_404(Student, pk=pk)
        template = "skoolbit/students/student_detail.html"
    else:
        student = get_object_or_404(Pupil, pk=pk)
        template = "skoolbit/pupils/pupil_detail.html"
    return render(request, template, {"student": student})

@custom_login_required
def student_create(request):
    if request.method == "POST":
        if request.session.get('is_tertiary'):
            form = StudentCreateForm(request.POST, business_profile=get_business_profile(request.user))
        else:
            form = PupilForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Student added successfully.")
            return redirect("skoolbit:student_list")
    else:
        if request.session.get('is_tertiary'):
            form = StudentCreateForm(business_profile=get_business_profile(request.user))
            template = "skoolbit/students/student_form.html"
        else:
            form = PupilForm(business_profile=get_business_profile(request.user))
            template = "skoolbit/pupils/pupil_form.html"
    return render(request, template, {"form": form})

@custom_login_required
def student_update(request, pk):
    is_tertiary = request.session.get('is_tertiary', None)
    if is_tertiary:
        student = get_object_or_404(Student, pk=pk)
        template = "skoolbit/students/student_form.html"
    elif is_tertiary is False:
        student = get_object_or_404(Pupil, pk=pk)
        template = "skoolbit/pupils/pupil_form.html"
    if request.method == "POST":
        if is_tertiary:
            form = StudentUpdateForm(request.POST, instance=student, business_profile=get_business_profile(request.user))
        else:
            form = PupilForm(request.POST, instance=student, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Student updated successfully.")
            return redirect("skoolbit:student_list")
    else:
        if is_tertiary:
            form = StudentUpdateForm(instance=student, business_profile=get_business_profile(request.user))
        else:
            form = PupilForm(instance=student, business_profile=get_business_profile(request.user))
    return render(request, template, {"form": form})

@custom_login_required
def student_delete(request, pk):
    is_tertiary = request.session.get('is_tertiary', None)
    if is_tertiary:
        student = get_object_or_404(Student, pk=pk)
        template = "skoolbit/students/student_confirm_delete.html"
    elif is_tertiary is False:
        student = get_object_or_404(Pupil, pk=pk)
        template = "skoolbit/pupils/pupil_confirm_delete.html"
    if request.method == "POST":
        student.delete()
        messages.success(request, "Student deleted successfully.")
        return redirect("skoolbit:student_list")
    return render(request, template, {"student": student})


# --- Fee Views ---
def subject_list(request):
    school = get_user_school(request.user)
    subjects = Subject.objects.filter(school=school).select_related("school").prefetch_related("class_levels").all()
    return render(request, "skoolbit/academics/subject_list.html", {"subjects": subjects})


@custom_login_required
def subject_create(request):
    if request.method == "POST":
        form = SubjectForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Subject created successfully.")
            return redirect("skoolbit:subject_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = SubjectForm( business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/subject_form.html", {"form": form, "title": "Create Subject"})


@custom_login_required
def subject_update(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == "POST":
        form = SubjectForm(request.POST, instance=subject, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Subject updated successfully.")
            return redirect("skoolbit:subject_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = SubjectForm(instance=subject, business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/subject_form.html", {"form": form, "title": "Edit Subject"})


# --- Fee Views ---
def fee_list(request):
    school = get_user_school(request.user)
    fees = Fee.objects.filter(term__session__school=school).select_related("term").prefetch_related("class_levels").all()
    return render(request, "skoolbit/fees/fee_list.html", {"fees": fees})


@custom_login_required
def fee_create(request):
    if request.method == "POST":
        form = FeeForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Fee created successfully.")
            return redirect("skoolbit:fee_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FeeForm( business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/fees/fee_form.html", {"form": form, "title": "Create Fee"})


@custom_login_required
def fee_update(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    if request.method == "POST":
        form = FeeForm(request.POST, instance=fee)
        if form.is_valid():
            form.save()
            messages.success(request, "Fee updated successfully.")
            return redirect("skoolbit:fee_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FeeForm(instance=fee)
    return render(request, "skoolbit/fees/fee_form.html", {"form": form, "title": "Edit Fee"})


# --- Academic Session Views ---
@custom_login_required
def session_list(request):
    school = get_user_school(request.user)
    set_school_session(request, school)
    sessions = AcademicSession.objects.filter(school=school).select_related('school').all()
    return render(request, "skoolbit/academics/session_list.html", {"sessions": sessions})


@custom_login_required
def session_create(request):
    if request.method == "POST":
        form = AcademicSessionForm(
            request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Academic session created successfully.")
            return redirect("skoolbit:session_list")
    else:
        form = AcademicSessionForm(
            business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/session_form.html", {"form": form, "title": "Create Session"})


@custom_login_required
def session_update(request, pk):
    session = get_object_or_404(AcademicSession, pk=pk)
    if request.method == "POST":
        form = AcademicSessionForm(
            request.POST, instance=session, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Academic session updated successfully.")
            return redirect("skoolbit:session_list")
    else:
        form = AcademicSessionForm(
            instance=session, business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/session_form.html", {"form": form, "title": "Edit Session"})


# --- Term Views ---
@custom_login_required
def term_list(request):
    school = get_user_school(request.user)
    set_school_session(request, school)
    terms = Term.objects.filter(session__school=school).select_related('session').all()
    return render(request, "skoolbit/academics/term_list.html", {"terms": terms})

@custom_login_required
def term_create(request):
    if request.method == "POST":
        form = TermForm(
            request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Term created successfully.")
            return redirect("skoolbit:term_list")
    else:
        form = TermForm(business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/term_form.html", {"form": form, "title": "Create Term"})


@custom_login_required
def term_update(request, pk):
    term = get_object_or_404(Term, pk=pk)
    if request.method == "POST":
        form = TermForm(request.POST, instance=term,
                        business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Term updated successfully.")
            return redirect("skoolbit:term_list")
    else:
        form = TermForm(
            instance=term, business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/term_form.html", {"form": form, "title": "Edit Term"})


# --- Class Level Views ---
@custom_login_required
def classlevel_list(request):
    # Select classes that belong to a school
    school = get_user_school(request.user)
    classes = ClassLevel.objects.filter(school=school).select_related('school').all()
    return render(request, "skoolbit/academics/classlevel_list.html", {"classes": classes})


def classlevel_create(request):
    if request.method == "POST":
        form = ClassLevelForm(
            request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Class level created successfully.")
            return redirect("skoolbit:classlevel_list")
    else:
        form = ClassLevelForm(
            business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/classlevel_form.html", {"form": form, "title": "Create Class Level"})


def classlevel_update(request, pk):
    classlevel = get_object_or_404(ClassLevel, pk=pk)
    if request.method == "POST":
        form = ClassLevelForm(request.POST, instance=classlevel,
                              business_profile=get_business_profile(request.user))
        if form.is_valid():
            form.save()
            messages.success(request, "Class level updated successfully.")
            return redirect("skoolbit:classlevel_list")
    else:
        form = ClassLevelForm(
            instance=classlevel, business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/academics/classlevel_form.html", {"form": form, "title": "Edit Class Level"})


@custom_login_required
@business_account_required
def school_profile_update(request, pk):
    # Check if user admin
    if request.user.role != 'admin':
        messages.error(
            request, "You do not have permission to access this page.")
        return redirect('skoolbit:dashboard')

    business_profile = get_business_profile(request.user)
    profile = SchoolProfile.objects.filter(pk=pk).first()

    # Check if the user has permission to edit this school profile
    if profile.admin != business_profile:
        messages.error(
            request, "You do not have permission to edit this school profile.")
        return redirect('skoolbit:dashboard')

    # Check if the user is trying to update their own profile
    if request.user != profile.admin.admin:
        messages.error(request, "You can only update your own school profile.")
        return redirect('skoolbit:dashboard')

    # Handle form submission
    if request.method == "POST":
        form = SchoolProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "School profile updated successfully.")
            return redirect("skoolbit:school_profile_update", pk=profile.pk)
        else:
            messages.error(request, "Please correct the errors in form.")
    else:
        form = SchoolProfileForm(instance=profile)

    return render(request, "skoolbit/school/school_profile.html", {"form": form, "profile": profile})


def index(request):
    context = {
        "show_feature":True,"year":2025
    }
    return render(request, 'skoolbit/school/index.html', context)


@custom_login_required
@business_account_required
@school_account_required
def dashboard(request):
    """Render the school dashboard."""

    # Fetch the school profile for the logged-in user
    business_profile = get_business_profile(request.user)
    school_profile = SchoolProfile.objects.filter(
        business=business_profile).first()

    # Check if users business has a school profile
    if business_profile.category != 'education':
        messages.error(
            request, "Your business profile is not categorized as an educational institution.")
        return redirect('console')

    if not school_profile:
        # If no profile exists, create a new one
        school_profile = SchoolProfile.objects.create(
            business=business_profile, name=business_profile.name)

    upcoming_events = Event.objects.filter(
        school=school_profile, end_date__gte=datetime.date.today()).order_by('end_date')[:5]
    # set school term and session if its current
    set_school_session(request, school_profile)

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
        'upcoming_events': upcoming_events,
        'school_profile': school_profile,
    }
    # Render the dashboard template with the school profile
    return render(request, 'skoolbit/school/dashboard.html', context)


@custom_login_required
def user_dashboard(request):
    """
    Renders the user dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    
    context = {
        "transactions": '',
    }
    return render(request, "skoolbit/users/dashboard.html", context)


@custom_login_required
@teacher_profile_required
def teacher_dashboard(request):
    """
    Renders the teacher dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    
    context = {
        "transactions": '',
    }
    return render(request, "skoolbit/teachers/dashboard.html", context)



@custom_login_required
def parent_dashboard(request):
    """
    Renders the parent dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    
    context = {
        "transactions": '',
    }
    return render(request, "skoolbit/parents/dashboard.html", context)



@custom_login_required
def student_dashboard(request):
    """
    Renders the stuudent dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    
    context = {
        "transactions": '',
    }
    return render(request, "skoolbit/students/dashboard.html", context)