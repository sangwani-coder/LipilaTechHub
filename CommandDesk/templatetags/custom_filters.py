from django import template

register = template.Library()

@register.filter
def comma_format(value):
    """
    Formats a number with commas as thousand separators and rounds to two decimal places.
    """
    try:
        return f"{float(value):,.2f}" 
    except (TypeError, ValueError):
        return value 