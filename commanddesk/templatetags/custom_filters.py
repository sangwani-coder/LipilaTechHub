from typing import Type
from django import template

register = template.Library()

@register.filter
def capitalize(value):
    """
    Capitalizes the first letter of a text
    """
    try:
        return value.capitalize()
    except (TypeError, ValueError):
        return value

@register.filter
def currency(value):
    """
    Formats a number with commas as thousand separators 
    and rounds to two decimal places.

    Example: 1000.00 -> 1,000.00
    
    """
    try:
        return f"{float(value):,.2f}" 
    except (TypeError, ValueError):
        return value


@register.filter
def has_role(user, role_name):
    """Return True if user is authenticated and has the given role string."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return getattr(user, "role", "") == str(role_name)

@register.filter
def currency_symbol(value):
    """
    Replaces currency code with symbol
    Example: ZMW -> K, USD -> $
    """
    try:
        if value=='ZMW':
            return 'K'
        elif value=='USD':
            return '$'
    except (TypeError, ValueError):
        return value
