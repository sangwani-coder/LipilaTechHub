from django.shortcuts import get_list_or_404, render, get_object_or_404, redirect
from django.urls import reverse
from django.http import Http404
from django.utils import timezone
from django.contrib import messages
import datetime
from django.contrib.auth import get_user_model

User = get_user_model()
from commanddesk.decorators import (
    custom_login_required, business_account_required, school_account_required,
    teacher_profile_required, admin_role_required)
from lipila.utils import get_business_profile
from .models import (
    SchoolProfile,
    AcademicSession, GuardianProfile, GuardianAssignment,
    Term, ClassLevel, Pupil, Event,
    Student, Teacher, SchoolProfile,
    Attendance, Fee, Subject)
from .forms import (SchoolProfileForm, AcademicSessionForm,
                    TermForm, ClassLevelForm, FeeForm, PupilForm,
                    SubjectForm, FeeAssignForm, FeeEditForm)
from .forms import GuardianAssignmentForm, GuardianUserForm, GuardianAssignForm
from .forms import (
    SchoolUserCreateForm, SchoolUserEditForm, TeacherCreateForm,
    TeacherUpdateForm, StudentCreateForm,
    StudentUpdateForm, EventForm)
from .utils import get_user_school, set_school_session, get_all_user_schools

# --- Event Views ---
@custom_login_required
def event_list(request):
    school = get_user_school(request.user)
    events = Event.objects.filter(school=school)
    return render(request, "skoolbit/events/event_list.html", {"school": school, "events": events})


@admin_role_required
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


@admin_role_required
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


@admin_role_required
@custom_login_required
def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk, school__business=get_business_profile(request.user))
    if request.method == "POST":
        event.delete()
        messages.success(request, "Event deleted successfully.")
        return redirect("skoolbit:event_list")
    return render(request, "skoolbit/events/event_confirm_delete.html", {"event": event})

# Teacher Views
@custom_login_required
def teacher_list(request):
    school = get_user_school(request.user)
    teachers = Teacher.objects.filter(school=school).select_related('user')
    return render(request, "skoolbit/teachers/teacher_list.html", {"teachers": teachers})


@admin_role_required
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


@admin_role_required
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


@custom_login_required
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


@admin_role_required
@custom_login_required
def teacher_delete(request, pk):
    school = get_user_school(request.user)
    teacher = get_object_or_404(Teacher, pk=pk, school=school)
    if request.method == "POST":
        teacher.delete()
        messages.success(request, "Teacher deleted successfully!")
        return redirect("skoolbit:teacher_list")
    return render(request, "skoolbit/teachers/teacher_confirm_delete.html", {"teacher": teacher})

# School User views
@custom_login_required
def user_list(request):
    business = get_business_profile(request.user)
    # Check if the user has a business profile
    if not business:
        messages.error(request, "You do not have permission to access this page.")
        return redirect('console')
    users = User.objects.filter(role__in=["admin", "teacher", "guardian", "sponsor", "staff", "student"], business=business)
    return render(request, "skoolbit/users/user_list.html", {"users": users})


@custom_login_required
def user_detail(request, pk):
    business = get_business_profile(request.user)
    user = get_object_or_404(User, pk=pk, role__in=["admin", "teacher", "guardian","sponsor", "staff", "student"], business=business)
    return render(request, "skoolbit/users/user_detail.html", {"user": user})


@admin_role_required
@custom_login_required
def user_create(request):
    business_profile = get_business_profile(request.user)
    if request.method == "POST":
        form = SchoolUserCreateForm(request.POST, request.FILES, business_profile=business_profile)
        form.business_profile = business_profile
        if form.is_valid():
            form.save()
            messages.success(request, "User created successfully.")
            return redirect("skoolbit:user_list")
    else:
        form = SchoolUserCreateForm(business_profile=business_profile)
    return render(request, "skoolbit/users/user_form.html", {"form": form})


@admin_role_required
@custom_login_required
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


@admin_role_required
@custom_login_required
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk, role__in=["admin", "teacher", "guardian","sponsor", "staff"])
    if request.method == "POST":
        user.delete()
        messages.success(request, "User deleted successfully.")
        return redirect("skoolbit:user_list")
    return render(request, "skoolbit/users/user_confirm_delete.html", {"user": user})


# Student Views
@custom_login_required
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
    is_tertiary = request.session.get('is_tertiary', None)
    if is_tertiary is None:
        school = get_user_school(request.user)
        set_school_session(request, school)
    is_tertiary = request.session.get('is_tertiary', None)
    if is_tertiary:
        student = get_object_or_404(Student, pk=pk)
        template = "skoolbit/students/student_detail.html"
    else:
        student = get_object_or_404(Pupil, pk=pk)
        fees = Fee.objects.filter(class_levels=student.class_level).select_related('term').all()
        template = "skoolbit/pupils/pupil_detail.html"
    return render(request, template, {"student": student, "fees":fees})


@custom_login_required
@admin_role_required
def student_create(request):
    if request.method == "POST":
        if request.session.get('is_tertiary'):
            form = StudentCreateForm(request.POST, business_profile=get_business_profile(request.user))
        else:
            form = PupilForm(request.POST, business_profile=get_business_profile(request.user))
        if form.is_valid():
            pupil = form.save(commit=False)
            pupil.save()
            guardian_code = form.cleaned_data.get("guardian_code")
            if guardian_code:
                from .utils import assign_guardian_to_school
                assign_guardian_to_school(guardian_code, pupil, get_user_school(request.user))

            messages.success(request, "Pupil added successfully.")
            return redirect("skoolbit:assign_guardian_to_pupil", pupil.id)
    else:
        if request.session.get('is_tertiary'):
            form = StudentCreateForm(business_profile=get_business_profile(request.user))
            template = "skoolbit/students/student_form.html"
        else:
            form = PupilForm(business_profile=get_business_profile(request.user))
            template = "skoolbit/pupils/pupil_form.html"
    return render(request, template, {"form": form})


@admin_role_required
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
            form = PupilForm(request.POST, instance=student,
                             business_profile=get_business_profile(request.user),
                             school_profile=get_user_school(request.user)
                             )
        if form.is_valid():
            pupil = form.save(commit = False)
            # chack if pupil has diffirent guardian, remove existing guardian and assign new one if changed
            if pupil.guardian:
                existing_guardian_assignment = GuardianAssignment.objects.filter(
                    student=pupil,
                    school=get_user_school(request.user)
                ).first()
                if existing_guardian_assignment and existing_guardian_assignment.guardian != pupil.guardian:
                    existing_guardian_assignment.delete()
                    guardian_code = form.cleaned_data.get("guardian_code")
                    if guardian_code:
                        from .utils import assign_guardian_to_school
                        assign_guardian_to_school(guardian_code, pupil, get_user_school(request.user))
            
            messages.success(request, "Student updated successfully.")
            return redirect("skoolbit:student_list")
    else:
        if is_tertiary:
            form = StudentUpdateForm(instance=student, business_profile=get_business_profile(request.user))
        else:
            form = PupilForm(instance=student, business_profile=get_business_profile(request.user), school_profile=get_user_school(request.user))
    return render(request, template, {"form": form})


@admin_role_required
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
@custom_login_required
def subject_list(request):
    school = get_user_school(request.user)
    subjects = Subject.objects.filter(school=school).select_related("school").prefetch_related("class_levels").all()
    return render(request, "skoolbit/subjects/subject_list.html", {"subjects": subjects})


@admin_role_required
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
    return render(request, "skoolbit/subjects/subject_form.html", {"form": form, "title": "Create Subject"})


@admin_role_required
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
    return render(request, "skoolbit/subjects/subject_form.html", {"form": form, "title": "Edit Subject"})


# --- Fee Views ---
@custom_login_required
def fee_list(request):
    school = get_user_school(request.user)
    fees = Fee.objects.filter(term__session__school=school).select_related("term").prefetch_related("class_levels").all()
    return render(request, "skoolbit/fees/fee_list.html", {"fees": fees})


@admin_role_required
@custom_login_required
def fee_create_unlinked(request):
    """Create a Fee without linking it to any ClassLevel yet."""
    business_profile = get_business_profile(request.user)

    if request.method == "POST":
        form = FeeForm(request.POST, business_profile=business_profile)
        if form.is_valid():
            fee = form.save(commit=False)
            fee.save()  # no class_levels added here
            messages.success(request, "Fee created successfully (not yet assigned to classes).")
            return redirect("skoolbit:fee_assign_classes")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        has_terms = Term.objects.filter(session__school__business=business_profile).exists()
        if not has_terms:
            messages.warning(request, "Please create academic terms before adding fees.")
            return redirect("skoolbit:term_create")
        form = FeeForm(business_profile=business_profile)
        # Optionally hide class_levels field in the form if you want:
        form.fields.pop("class_levels", None)

    return render(
        request,
        "skoolbit/fees/fee_form.html",
        {"form": form, "title": "Create Fee (Unlinked)"},
    )

@admin_role_required
@custom_login_required
def fee_assign_classes(request):
    """Assign existing unlinked fees to one or more class levels."""
    business_profile = get_business_profile(request.user)

    if request.method == "POST":
        form = FeeAssignForm(request.POST, business_profile=business_profile)
        if form.is_valid():
            selected_fees = form.cleaned_data["fees"]
            selected_classes = form.cleaned_data["class_levels"]
            count = 0
            for fee in selected_fees:
                fee.class_levels.add(*selected_classes)
                count += 1
            messages.success(
                request,
                f"{count} fee(s) assigned successfully to {selected_classes.count()} class level(s).",
            )
            return redirect("skoolbit:fee_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FeeAssignForm(business_profile=business_profile)

    return render(
        request,
        "skoolbit/fees/fee_assign.html",
        {"form": form, "title": "Assign Fees to Class Levels"},
    )


@admin_role_required
@custom_login_required
def fee_update(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    if request.method == "POST":
        form = FeeEditForm(request.POST, instance=fee)
        if form.is_valid():
            form.save()
            messages.success(request, "Fee updated successfully.")
            return redirect("skoolbit:fee_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FeeEditForm(instance=fee)
    return render(request, "skoolbit/fees/fee_form.html", {"form": form, "title": "Edit Fee"})


# --- Academic Session Views ---
@custom_login_required
def session_list(request):
    school = get_user_school(request.user)
    set_school_session(request, school)
    sessions = AcademicSession.objects.filter(school=school).select_related('school').all()
    return render(request, "skoolbit/sessions/session_list.html", {"sessions": sessions})


@admin_role_required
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
    return render(request, "skoolbit/sessions/session_form.html", {"form": form, "title": "Create Session"})


@admin_role_required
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
    return render(request, "skoolbit/sessions/session_form.html", {"form": form, "title": "Edit Session"})


# --- Term Views ---
@custom_login_required
def term_list(request):
    school = get_user_school(request.user)
    set_school_session(request, school)
    terms = Term.objects.filter(session__school=school).select_related('session').all()
    return render(request, "skoolbit/sessions/term_list.html", {"terms": terms})


@admin_role_required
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
        # Check if there any sessions created
        has_sessions = AcademicSession.objects.filter(
            school__business=get_business_profile(request.user)
        ).exists()
        if not has_sessions:
            messages.warning(request, "Please create academic sessions before adding terms.")
            return redirect("skoolbit:session_create")
        form = TermForm(business_profile=get_business_profile(request.user))
    return render(request, "skoolbit/sessions/term_form.html", {"form": form, "title": "Create Term"})


@admin_role_required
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
    return render(request, "skoolbit/sessions/term_form.html", {"form": form, "title": "Edit Term"})


# --- Class Level Views ---
@custom_login_required
def classlevel_list(request):
    # Select classes that belong to a school
    school = get_user_school(request.user)
    classes = ClassLevel.objects.filter(school=school).select_related('school').all()
        
    
    return render(request, "skoolbit/academics/classlevel_list.html",
                  { "classes": classes})

@custom_login_required
def classlevel_detail(request, pk):
    classlevel = get_object_or_404(ClassLevel, pk=pk)
    if request.session['is_tertiary']:
        students = Student.objects.filter(class_level=classlevel).all()
    else:
        students = Pupil.objects.filter(class_level=classlevel).all()
    subjects = Subject.objects.filter(class_levels=classlevel).all()
    fees = Fee.objects.filter(class_levels=classlevel).select_related('term').all()
    return render(request, "skoolbit/academics/classlevel_detail.html", {
        "classlevel": classlevel,
        "students": students,
        "subjects": subjects,
        "fees": fees,
    })

@custom_login_required
def classlevel_students(request, pk):
    classlevel = get_object_or_404(ClassLevel, pk=pk)
    if request.session['is_tertiary']:
        students = Student.objects.filter(class_level=classlevel).all()
    else:
        students = Pupil.objects.filter(class_level=classlevel).all()
    
    return render(request, "skoolbit/academics/classlevel_students.html", {
        "classlevel": classlevel,
        "students": students,
        "total_students": students.count(),
    })


@custom_login_required
def classlevel_fees(request, pk):
    classlevel = get_object_or_404(ClassLevel, pk=pk)
    fees = Fee.objects.filter(class_levels=classlevel).select_related('term').all()
    return render(request, "skoolbit/academics/classlevel_fees.html", {"classlevel": classlevel, "fees": fees})

@custom_login_required
def classlevel_add_fee(request, pk):
    classlevel = get_object_or_404(ClassLevel, pk=pk)
    business_profile = get_business_profile(request.user)

    if request.method == "POST":
        form = FeeForm(request.POST, business_profile=business_profile, single_class=True)
        if form.is_valid():
            existing_fee = form.cleaned_data.get("existing_fee")
            if existing_fee:
                # Just link the selected fee
                existing_fee.class_levels.add(classlevel)
                messages.success(request, f"Fee '{existing_fee.name}' linked to {classlevel.name}.")
            else:
                # Create a new fee
                fee = form.save(commit=False)
                fee.save()
                fee.class_levels.add(classlevel)
                messages.success(request, f"New fee '{fee.name}' added to {classlevel.name}.")
            return redirect("skoolbit:classlevel_fees", pk=classlevel.pk)
    else:
        form = FeeForm(business_profile=business_profile, single_class=True)

    return render(
        request,
        "skoolbit/fees/fee_form2.html",
        {"form": form, "title": f"Add Fee to {classlevel.name}", "classlevel": classlevel},
    )

@admin_role_required
@custom_login_required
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


@admin_role_required
@custom_login_required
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


@admin_role_required
@custom_login_required
@business_account_required
def school_profile_update(request, pk):
    
    business_profile = get_business_profile(request.user)
    profile = SchoolProfile.objects.filter(pk=pk, business=business_profile).first()

    # Handle form submission
    if request.method == "POST":
        form = SchoolProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "School profile updated successfully.")
            return redirect("skoolbit:dashboard")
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


@admin_role_required
@custom_login_required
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

    naive_dt = datetime.datetime.now()
    local_tz = timezone.get_current_timezone()
    aware_dt = timezone.make_aware(naive_dt, local_tz)
    upcoming_events = Event.objects.filter(
        school=school_profile, end_date__gte=aware_dt).order_by('end_date')[:5]
    # set school term and session if its current
    set_school_session(request, school_profile)

    # Get todays attendance with status present and late
    today = aware_dt.date()
    attendance_today = Attendance.objects.filter(
        date=today, status__in=['present', 'late']).count()

    # Get total classes, students, and teachers
    total_classes = ClassLevel.objects.filter(school=school_profile).count()
    total_students = Student.objects.filter(
        class_level__school=school_profile).count()
    total_teachers = Teacher.objects.filter(school=school_profile).count()
    events = Event.objects.filter(school=school_profile)
    request.session['primary_currency'] = school_profile.currency
    context = {
        'attendance_today': attendance_today,
        'total_classes': total_classes,
        'total_students': total_students,
        'total_teachers': total_teachers,
        'upcoming_events': upcoming_events,
        'school_profile': school_profile,
        'events': events,
    }
    # Render the dashboard template with the school profile
    return render(request, 'skoolbit/school/dashboard.html', context)


@custom_login_required
def role_selection(request):
    
    return render(request, "skoolbit/users/role_selection.html")


@custom_login_required
@teacher_profile_required
def teacher_dashboard(request):
    """
    Renders the teacher dashboard
    """
    school =  get_user_school(request.user)
    set_school_session(request, school)
    context = {
        "classes": '',
        "subjects":'',
    }
    return render(request, "skoolbit/teachers/dashboard.html", context)



@custom_login_required
def guardian_dashboard(request):
    """
    Renders the parent dashboard
    """
    schools = get_all_user_schools(request.user)
    if schools.count() > 1:
        return redirect("skoolbit:guardian_dashboard_system_wide")
    school =  get_user_school(request.user)
    set_school_session(request, school)
    
    try:
        guardian_profile =  get_object_or_404(GuardianProfile, user=request.user)
        guardian = get_object_or_404(GuardianAssignment, guardian=guardian_profile,
                                 school=get_user_school(request.user))
    except Http404:
        messages.info(request, 'You have no permissions to access this page.')
        return redirect("skoolbit:role_selection")
    pupils = get_list_or_404(Pupil, guardian=guardian)
    
    context = {
        "pupils": pupils,
    }
    return render(request, "skoolbit/guardians/dashboard.html", context)


@custom_login_required
def guardian_dashboard_system_wide(request):
    """
    Renders the parent dashboard
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        guardian_profile =  get_object_or_404(GuardianProfile, user=request.user)
        guardian = get_object_or_404(GuardianAssignment, guardian=guardian_profile,
                                 school=get_user_school(request.user))
    except Http404:
        messages.info(request, 'You have no permissions to access this page.')
        return redirect("skoolbit:role_selection")
    schools = get_all_user_schools(request.user)
    pupils = get_list_or_404(Pupil, guardian=guardian)
    
    context = {
        "pupils": pupils,
        "schools": schools,
    }
    return render(request, "skoolbit/guardians/system_dashboard.html", context)

@custom_login_required
def guardian_switch_school(request, school_pk):
    schools = get_all_user_schools(request.user)
    school = schools.filter(pk=school_pk).first()
    if not school:
        messages.error(request, "You do not have permission to access the selected school.")
        return redirect("skoolbit:guardian_dashboard_system_wide")
    request.session['school_pk'] = school.pk
    set_school_session(request, school)
    messages.success(request, f"Switched to {school.name} successfully.")
    return redirect("skoolbit:guardian_dashboard")

@custom_login_required
def student_dashboard(request):
    """
    Renders the stuudent dashboard
    """
        
    context = {
        "transactions": '',
    }
    return render(request, "skoolbit/students/dashboard.html", context)


@admin_role_required
@custom_login_required
def guardian_list(request):
    school = get_user_school(request.user)
    guardians = GuardianAssignment.objects.filter(school=school).select_related('guardian').prefetch_related('student').all()
    return render(request, "skoolbit/guardians/guardian_list.html", {"guardians": guardians})


@admin_role_required
@custom_login_required
def guardian_detail(request, pk):
    guardian = get_object_or_404(GuardianAssignment, pk=pk, school=get_user_school(request.user))
    try:
        pupils = get_list_or_404(Pupil, guardian=guardian)
    except Http404:
        pupils=[]
    return render(request, "skoolbit/guardians/guardian_detail.html", {"guardian": guardian, "pupils": pupils})


@admin_role_required
@custom_login_required
def guardian_delete(request, pk):
    school = get_user_school(request.user)
    guardian = get_object_or_404(GuardianProfile, pk=pk)
    guardian_assg = get_object_or_404(GuardianAssignment, guardian=guardian, school=school)
    if request.method == "POST":
        guardian_assg.delete()
        messages.success(request, "Guardian deleted successfully!")
        return redirect("skoolbit:guardian_list")
    return render(request, "skoolbit/guardians/guardian_confirm_delete.html", {"guardian": guardian_assg})


# Guardian management
# views.py — when school admin creates guardian manually
@custom_login_required
def add_guardian(request):
    school = get_user_school(request.user)
    if request.method == "POST":
        form = GuardianUserForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = "guardian"
            # Attach school context for the signal
            user._school_context = school.id
            user.save()  # triggers the signal
            messages.success(request, "Guardian created and assigned to this school.")
            return redirect("skoolbit:guardian_list")
    else:
        form = GuardianUserForm()
    return render(request, "skoolbit/guardians/add_guardian.html", {"form": form})


@custom_login_required
def assign_guardian_to_pupil(request, pk):
    pupil = get_object_or_404(Pupil, id=pk)
    school = pupil.class_level.school # We already know the pupils school from their class level

    if request.method == "POST":
        form = GuardianAssignmentForm(request.POST, pupil=pupil, school=school)
        if form.is_valid():
            guardian_assignment = form.save(commit=False)
            guardian_assignment.student = pupil
            guardian_assignment.save()
            messages.success(request, "Guardian successfully assigned to pupil.")
            return redirect("skoolbit:student_detail", pk=pupil.id)
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = GuardianAssignmentForm(pupil=pupil, school=school)

    return render(
        request,
        "skoolbit/guardians/assign_guardian.html",
        {
            "form": form,
            "pupil": pupil,
            "title": f"Assign Guardian to {pupil.get_full_name}",
        },
    )


@custom_login_required
def assign_existing_guardian(request):
    school = get_user_school(request.user)

    if request.method == "POST":
        form = GuardianAssignForm(request.POST, school=school)
        if form.is_valid():
            assignment = form.save()
            messages.success(
                request,
                f"Guardian {assignment.guardian.user.get_full_name() or assignment.guardian.user.email} assigned successfully."
            )
            return redirect("skoolbit:guardian_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = GuardianAssignForm(school=school)

    return render(
        request,
        "skoolbit/guardians/assign_existing_guardian.html",
        {"form": form, "title": "Assign Existing Guardian to School"},
    )