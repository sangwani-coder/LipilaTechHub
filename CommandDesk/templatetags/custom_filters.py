from django import template

register = template.Library()

@register.filter
def comma_format(value):
    """
    Formats a number with commas as thousand separators.
    """
    try:
        return f"{value:,}"
    except (TypeError, ValueError):
        return value
