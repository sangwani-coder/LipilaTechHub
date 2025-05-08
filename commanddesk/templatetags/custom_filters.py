from django import template

register = template.Library()

@register.filter
def comma_format(value):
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
def none_to_empty(value):
    """
    Converts None to an empty string.
    
    Example: None -> ''
    
    """
    return '' if value is None else value