from django import template
from datetime import timedelta

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Get item from dictionary by key."""
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None


@register.filter
def add_days(date, days):
    """Add days to a date."""
    try:
        days = int(days)
        return date + timedelta(days=days)
    except (ValueError, TypeError):
        return date


@register.filter
def subtract(value, arg):
    """Subtract arg from value."""
    try:
        return value - int(arg)
    except (ValueError, TypeError):
        return value


@register.filter
def format_hours(hours):
    """Format hours to readable format."""
    if hours is None:
        return 'N/A'
    try:
        hours = float(hours)
        if hours < 24:
            return f"{hours:.1f} hours"
        else:
            days = hours / 24
            return f"{days:.1f} days"
    except (ValueError, TypeError):
        return 'N/A'
