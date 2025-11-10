from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps


def hr_required(function=None, login_url='accounts:admin_login'):
    """
    Decorator for views that checks that the user is HR,
    redirecting to the login page if necessary.
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and u.is_hr,
        login_url=login_url,
        redirect_field_name=None
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

def admin_required(function=None, login_url='accounts:admin_login'):
    """
    Decorator for views that checks that the user is Admin or HR,
    redirecting to the login page if necessary.
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and (u.is_hr or u.is_admin),
        login_url=login_url,
        redirect_field_name=None
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

def staff_required(function):
    @wraps(function)
    def wrap(request, *args, **kwargs):
        if request.user.is_authenticated and (request.user.is_station_manager or request.user.is_accountant):
            return function(request, *args, **kwargs)
        else:
            messages.error(request, "Access denied. Staff permissions required.")
            return redirect('accounts:staff_login')
    return wrap