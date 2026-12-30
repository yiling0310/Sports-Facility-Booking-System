from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from apps.audit_logs.models import AuditLog
from apps.audit_logs.utils import get_client_ip, log_action
from .forms import EmailAuthenticationForm, RegistrationForm


MAX_FAILED_LOGINS = 5
MAX_REGISTRATIONS_PER_HOUR = 5
LOCKOUT_WINDOW = timedelta(minutes=15)


@sensitive_post_parameters("password1", "password2")
@never_cache
def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    # Limit automated sign-ups from one address.
    if request.method == "POST" and AuditLog.objects.filter(
        action="STUDENT_REGISTERED", ip_address=get_client_ip(request),
        created_at__gte=timezone.now() - timedelta(hours=1),
    ).count() >= MAX_REGISTRATIONS_PER_HOUR:
        log_action(action="REGISTRATION_BLOCKED", entity_type="User",
                   description="Too many registrations from one address.", request=request)
        messages.error(request, "Too many registrations. Try again later.")
        return render(request, "accounts/register.html", {"form": RegistrationForm()}, status=429)

    form = RegistrationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()

        log_action(
            user=user,
            action="STUDENT_REGISTERED",
            entity_type="User",
            entity_id=user.user_id,
            description="A student account was registered and accepted the privacy notice.",
            request=request,
        )

        messages.success(
            request,
            "Your student account has been created. You can now log in."
        )

        return redirect("accounts:login")

    return render(request, "accounts/register.html", {"form": form})


@sensitive_post_parameters("password")
@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    selected_role = (
        request.POST.get("portal")
        or request.GET.get("role")
        or "Student"
    )

    allowed_roles = {"Student", "Staff", "Admin"}

    if selected_role not in allowed_roles:
        selected_role = "Student"

    # Brute-force protection: lock an email after repeated failures.
    failure_note = f"Failed login for {request.POST.get('username', '').strip().lower()[:100]}"
    if request.method == "POST" and AuditLog.objects.filter(
        action="LOGIN_FAILED", description=failure_note,
        created_at__gte=timezone.now() - LOCKOUT_WINDOW,
    ).count() >= MAX_FAILED_LOGINS:
        log_action(action="LOGIN_BLOCKED", entity_type="User",
                   description=failure_note, request=request)
        messages.error(request, "Too many failed attempts. Try again in 15 minutes.")
        return render(request, "accounts/login.html", {
            "form": EmailAuthenticationForm(request=request),
            "selected_role": selected_role,
        }, status=429)

    form = EmailAuthenticationForm(
        request=request,
        data=request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        user = form.get_user()

        actual_role = getattr(
            getattr(user, "role", None),
            "role_name",
            ""
        )

        # Verify selected portal against the user's actual database role.
        if actual_role.strip().casefold() != selected_role.casefold():

            form.add_error(
                None,
                "Invalid email, password or portal."
            )

        else:

            login(request, user)

            log_action(
                user=user,
                action="USER_LOGIN",
                entity_type="User",
                entity_id=user.user_id,
                description="User logged in and accepted the privacy notice.",
                request=request,
            )

            messages.success(
                request,
                "You have logged in successfully."
            )

            return redirect("accounts:dashboard")

    if request.method == "POST" and request.POST.get("consent"):
        log_action(action="LOGIN_FAILED", entity_type="User",
                   description=failure_note, request=request)

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "selected_role": selected_role
        }
    )


@require_POST
@login_required
def logout_view(request):

    user = request.user

    log_action(
        user=user,
        action="USER_LOGOUT",
        entity_type="User",
        entity_id=user.user_id,
        description="User logged out.",
        request=request,
    )

    logout(request)

    messages.success(request, "You have logged out.")

    return redirect("accounts:login")


@login_required
def dashboard_view(request):

    role_name = getattr(
        getattr(request.user, "role", None),
        "role_name",
        None
    )

    if role_name == "Admin":
        return redirect("admin_portal:dashboard")
    if role_name == "Student":
        return redirect("student:dashboard")

    # Student and Staff dashboards are implemented by their respective owners.
    return render(
        request,
        "accounts/dashboard.html",
        {"role_name": role_name}
    )