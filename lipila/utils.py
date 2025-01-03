from django.contrib.contenttypes.models import ContentType
from .models import Businesse
from smartskool.models import School, LoanVendor

def get_user_business(user):
    """
    Fetch the business associated with a user.
    Returns:
        BusinessEntity instance if it exists, None otherwise.
    """
    business_models = [School, LoanVendor, Businesse]
    for model in business_models:
        try:
            return model.objects.get(owner=user)
        except model.DoesNotExist:
            continue
    return None