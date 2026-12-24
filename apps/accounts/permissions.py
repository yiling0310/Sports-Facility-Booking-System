from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Allow access only to authenticated users with one of the given Roles."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            role_name = getattr(getattr(request.user, "role", None), "role_name", None)
            if role_name not in allowed_roles:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def admin_required(view_func):
    return role_required("Admin")(view_func)


def staff_required(view_func):
    return role_required("Staff")(view_func)


def student_required(view_func):
    return role_required("Student")(view_func)
