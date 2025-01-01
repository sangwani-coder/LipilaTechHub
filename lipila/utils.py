from lipila.models import Businesse


def get_user_business(user):
    """
    Fetch the business associated with a user.
    Returns:
        Businesse instance if it exists, None otherwise.
    """
    try:
        return Businesse.objects.get(owner=user)
    except Businesse.DoesNotExist:
        return None
