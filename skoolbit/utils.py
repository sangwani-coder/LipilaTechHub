from django.shortcuts import get_object_or_404
from django.http import Http404
from django.utils import timezone

from .models import (
    SchoolProfile, AcademicSession, Term, 
    GuardianAssignment, GuardianProfile)
from lipila.utils import get_business_profile


def set_school_session(request, school):
    """
    Set the current school session in the request.
    Args:
        request: HttpRequest object.
        school: SchoolProfile instance.
    """
    request.session["last_login"] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
    if school:
        request.session['is_tertiary'] = school.is_tertiary
        request.session['school_profile_id'] = school.id
        request.session['school_name'] = school.name if school.name else None
        request.session['school_currency'] = school.currency if school.currency else 'ZMW'
        current_session = AcademicSession.objects.filter(
        school=school, is_current=True).first()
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
                            

def get_user_school(user):
    """
    Fetch a single school associated with a user.
    Returns:
        SchoolProfile instance if it exists,
        None otherwise.
    """
    try:
        if user.role =='admin':
            business_profile = get_business_profile(user)
            return SchoolProfile.objects.get(business=business_profile)
        else:
            business_profile = user.business
            return SchoolProfile.objects.get(business=business_profile)
    except SchoolProfile.DoesNotExist:
        return None

def get_all_user_schools(user):
    """
    Fetch all schools associated with a user.
    Returns:
        SchoolProfile instances if exists,
        None otherwise.
    """
    if user.role =='guardian':
        try:
            guardian_profile =  get_object_or_404(GuardianProfile, user=user)
            guardian = get_object_or_404(GuardianAssignment, guardian=guardian_profile,
                                    school=get_user_school(user))
            schools = SchoolProfile.objects.filter(business__school__guardian=guardian)
            return schools
        except Http404:
            return None
    return None