# decorators.py

from django.contrib.auth.decorators import user_passes_test

def admin_required(view_func):
    decorated_view_func = user_passes_test(lambda u: u.is_admin, login_url='unauthorized')(view_func)
    return decorated_view_func

def manager_required(view_func):
    decorated_view_func = user_passes_test(lambda u: u.is_manager, login_url='unauthorized')(view_func)
    return decorated_view_func

def staff_required(view_func):
    decorated_view_func = user_passes_test(lambda u: u.is_staff_user, login_url='unauthorized')(view_func)
    return decorated_view_func
