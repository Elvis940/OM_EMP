from django import template
from django.urls import reverse

register = template.Library()

@register.filter
def default_url(value, fallback_url_name):
    """Return value if truthy, otherwise reverse the fallback URL name"""
    if value:
        return value
    try:
        return reverse(fallback_url_name)
    except:
        return '#'