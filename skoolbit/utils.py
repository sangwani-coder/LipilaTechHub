from .models import SchoolProfile, AcademicSession, Term
from lipila.utils import get_business_profile


def set_school_session(request, school):
    """
    Set the current school session in the request.
    Args:
        request: HttpRequest object.
        school: SchoolProfile instance.
    """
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
    Fetch the school associated with a user.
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