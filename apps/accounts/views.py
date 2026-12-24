from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.audit_logs.utils import log_action
from .forms import EmailAuthenticationForm, RegistrationForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    form = RegistrationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()

        log_action(
            user=user,
            action="STUDENT_REGISTERED",
            entity_type="User",
            entity_id=user.user_id,
            description="A student account was registered.",
            request=request,
        )

        messages.success(
            request,
            "Your student account has been created. You can now log in."
        )

        return redirect("accounts:login")

    return render(request, "accounts/register.html", {"form": form})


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
                f"These credentials do not belong to the {selected_role} portal."
            )

        else:

            login(request, user)

            log_action(
                user=user,
                action="USER_LOGIN",
                entity_type="User",
                entity_id=user.user_id,
                description="User logged in successfully.",
                request=request,
            )

            messages.success(
                request,
                "You have logged in successfully."
            )

            return redirect("accounts:dashboard")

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

    # Student and Staff dashboards are implemented by their respective owners.
    return render(
        request,
        "accounts/dashboard.html",
        {"role_name": role_name}
    )