from datetime import date as date_type

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts.models import Role
from apps.accounts.permissions import admin_required
from apps.audit_logs.models import AuditLog
from apps.audit_logs.utils import log_action
from apps.bookings.models import Booking, BookingSlot
from apps.sports.models import Facility, Sport

from .forms import (AdminUserCreateForm, AdminUserUpdateForm,
                    SportForm, FacilityForm, BookingSlotForm)

User = get_user_model()


def _log_admin(request, action, entity_type, entity_id, description):
    log_action(user=request.user, action=action, entity_type=entity_type,
               entity_id=entity_id, description=description, request=request)


@admin_required
def dashboard_view(request):
    context = {
        "user_count": User.objects.count(),
        "student_count": User.objects.filter(role__role_name="Student").count(),
        "staff_count": User.objects.filter(role__role_name="Staff").count(),
        "admin_count": User.objects.filter(role__role_name="Admin").count(),
        "sport_count": Sport.objects.count(),
        "facility_count": Facility.objects.count(),
        "slot_count": BookingSlot.objects.count(),
        "booking_count": Booking.objects.count(),
        "pending_booking_count": Booking.objects.filter(booking_status="Pending").count(),
        "recent_bookings": Booking.objects.select_related("user", "slot__facility", "slot__facility__sport").order_by("-created_at")[:6],
        "recent_logs": AuditLog.objects.select_related("user").order_by("-created_at")[:6],
    }
    return render(request, "admin_portal/dashboard.html", context)


@admin_required
def user_list_view(request):
    query = request.GET.get("q", "").strip()
    role_filter = request.GET.get("role", "").strip()
    status_filter = request.GET.get("status", "").strip()
    users = User.objects.select_related("role").order_by("user_id")
    if query:
        users = users.filter(Q(full_name__icontains=query) | Q(email__icontains=query) | Q(student_id__icontains=query))
    if role_filter in {"Student", "Staff", "Admin"}:
        users = users.filter(role__role_name=role_filter)
    if status_filter == "active":
        users = users.filter(is_active=True)
    elif status_filter == "inactive":
        users = users.filter(is_active=False)
    return render(request, "admin_portal/users.html", {
        "users": users, "query": query, "role_filter": role_filter,
        "status_filter": status_filter, "role_options": Role.objects.order_by("role_name"),
    })


@admin_required
@require_http_methods(["GET", "POST"])
def user_create_view(request):
    form = AdminUserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        target = form.save()
        _log_admin(request, "ADMIN_USER_CREATED", "User", target.user_id, f"Created {target.role.role_name} account.")
        messages.success(request, "User account created successfully.")
        return redirect("admin_portal:users")
    return render(request, "admin_portal/user_create.html", {"form": form})


@admin_required
@require_http_methods(["GET", "POST"])
def user_update_view(request, user_id):
    target = get_object_or_404(User, user_id=user_id)
    form = AdminUserUpdateForm(request.POST or None, instance=target)
    if request.method == "POST" and form.is_valid():
        role = form.cleaned_data["role"]
        active = form.cleaned_data["is_active"]
        if target.pk == request.user.pk and (role.role_name != "Admin" or not active):
            form.add_error(None, "You cannot remove your own Admin access or deactivate your account.")
        elif target.role.role_name == "Admin" and target.is_active and (role.role_name != "Admin" or not active) and User.objects.filter(role__role_name="Admin", is_active=True).count() <= 1:
            form.add_error(None, "The last active Admin account cannot be removed or deactivated.")
        else:
            old_role, old_active = target.role.role_name, target.is_active
            updated = form.save()
            _log_admin(request, "ADMIN_USER_UPDATED", "User", updated.user_id,
                       f"Updated profile. Role: {old_role} -> {updated.role.role_name}; Active: {old_active} -> {updated.is_active}.")
            messages.success(request, "User details updated.")
            return redirect("admin_portal:users")
    return render(request, "admin_portal/user_edit.html", {"form": form, "target_user": target})


@admin_required
def sport_list_view(request):
    return render(request, "admin_portal/sports.html", {"sports": Sport.objects.all().order_by("sport_name")})


@admin_required
@require_http_methods(["GET", "POST"])
def sport_create_view(request):
    form = SportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save()
        _log_admin(request, "ADMIN_SPORT_CREATED", "Sport", item.pk, f"Created sport: {item.sport_name}")
        messages.success(request, "Sport created successfully.")
        return redirect("admin_portal:sports")
    return render(request, "admin_portal/item_form.html", {"form": form, "page_title": "Add Sport", "back_url": "admin_portal:sports"})


@admin_required
@require_http_methods(["GET", "POST"])
def sport_update_view(request, sport_id):
    item = get_object_or_404(Sport, pk=sport_id)
    form = SportForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        item = form.save()
        _log_admin(request, "ADMIN_SPORT_UPDATED", "Sport", item.pk, f"Updated sport: {item.sport_name}")
        messages.success(request, "Sport updated successfully.")
        return redirect("admin_portal:sports")
    return render(request, "admin_portal/item_form.html", {"form": form, "page_title": "Edit Sport", "back_url": "admin_portal:sports"})


@admin_required
@require_POST
def sport_delete_view(request, sport_id):
    item = get_object_or_404(Sport, pk=sport_id)
    name, pk = item.sport_name, item.pk
    try:
        item.delete()
    except ProtectedError:
        messages.error(request, f'Cannot delete "{name}" because facilities are linked to this sport. Remove or reassign those facilities first.')
    else:
        _log_admin(request, "ADMIN_SPORT_DELETED", "Sport", pk, f"Deleted sport: {name}")
        messages.success(request, "Sport deleted successfully.")
    return redirect("admin_portal:sports")


@admin_required
def facility_list_view(request):
    query = request.GET.get("q", "").strip()
    sport_id = request.GET.get("sport", "").strip()
    facilities = Facility.objects.select_related("sport").order_by("facility_name")
    if query:
        facilities = facilities.filter(Q(facility_name__icontains=query) | Q(location__icontains=query))
    if sport_id.isdigit():
        facilities = facilities.filter(sport_id=int(sport_id))
    return render(request, "admin_portal/facilities.html", {"facilities": facilities, "sports": Sport.objects.all().order_by("sport_name"), "query": query, "sport_filter": sport_id})


@admin_required
@require_http_methods(["GET", "POST"])
def facility_create_view(request):
    form = FacilityForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save()
        _log_admin(request, "ADMIN_FACILITY_CREATED", "Facility", item.pk, f"Created facility: {item.facility_name}")
        messages.success(request, "Facility created successfully.")
        return redirect("admin_portal:facilities")
    return render(request, "admin_portal/item_form.html", {"form": form, "page_title": "Add Facility", "back_url": "admin_portal:facilities"})


@admin_required
@require_http_methods(["GET", "POST"])
def facility_update_view(request, facility_id):
    item = get_object_or_404(Facility, pk=facility_id)
    form = FacilityForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        item = form.save()
        _log_admin(request, "ADMIN_FACILITY_UPDATED", "Facility", item.pk, f"Updated facility: {item.facility_name}")
        messages.success(request, "Facility updated successfully.")
        return redirect("admin_portal:facilities")
    return render(request, "admin_portal/item_form.html", {"form": form, "page_title": "Edit Facility", "back_url": "admin_portal:facilities"})


@admin_required
@require_POST
def facility_delete_view(request, facility_id):
    item = get_object_or_404(Facility, pk=facility_id)
    name, pk = item.facility_name, item.pk
    try:
        item.delete()
    except ProtectedError:
        messages.error(request, f'Cannot delete "{name}" because booking slots are linked to this facility. Remove or reassign those slots first.')
    else:
        _log_admin(request, "ADMIN_FACILITY_DELETED", "Facility", pk, f"Deleted facility: {name}")
        messages.success(request, "Facility deleted successfully.")
    return redirect("admin_portal:facilities")


@admin_required
def slot_list_view(request):
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    slots = BookingSlot.objects.select_related("facility", "facility__sport").order_by("booking_date", "start_time")
    if query:
        slots = slots.filter(Q(facility__facility_name__icontains=query) | Q(facility__location__icontains=query))
    if status in {"Available", "Unavailable"}:
        slots = slots.filter(status=status)
    return render(request, "admin_portal/booking_slots.html", {"slots": slots, "query": query, "status_filter": status})


@admin_required
@require_http_methods(["GET", "POST"])
def slot_create_view(request):
    form = BookingSlotForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save()
        _log_admin(request, "ADMIN_SLOT_CREATED", "Booking_Slot", item.pk, f"Created booking slot {item.pk}.")
        messages.success(request, "Booking slot created successfully.")
        return redirect("admin_portal:booking_slots")
    return render(request, "admin_portal/item_form.html", {"form": form, "page_title": "Add Booking Slot", "back_url": "admin_portal:booking_slots"})


@admin_required
@require_http_methods(["GET", "POST"])
def slot_update_view(request, slot_id):
    item = get_object_or_404(BookingSlot, pk=slot_id)
    form = BookingSlotForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        item = form.save()
        _log_admin(request, "ADMIN_SLOT_UPDATED", "Booking_Slot", item.pk, f"Updated booking slot {item.pk}.")
        messages.success(request, "Booking slot updated successfully.")
        return redirect("admin_portal:booking_slots")
    return render(request, "admin_portal/item_form.html", {"form": form, "page_title": "Edit Booking Slot", "back_url": "admin_portal:booking_slots"})


@admin_required
@require_POST
def slot_delete_view(request, slot_id):
    item = get_object_or_404(BookingSlot, pk=slot_id)
    pk = item.pk
    try:
        item.delete()
    except ProtectedError:
        messages.error(request, f"Cannot delete Booking Slot #{pk} because booking records are linked to it. Historical booking records are protected.")
    else:
        _log_admin(request, "ADMIN_SLOT_DELETED", "Booking_Slot", pk, f"Deleted booking slot {pk}.")
        messages.success(request, "Booking slot deleted successfully.")
    return redirect("admin_portal:booking_slots")


@admin_required
def booking_list_view(request):
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    bookings = Booking.objects.select_related("user", "slot", "slot__facility", "slot__facility__sport", "approved_by").order_by("-created_at")
    if query:
        filters = Q(user__full_name__icontains=query) | Q(user__email__icontains=query) | Q(slot__facility__facility_name__icontains=query)
        if query.isdigit():
            filters |= Q(booking_id=int(query))
        bookings = bookings.filter(filters)
    if status in {choice[0] for choice in Booking.STATUS_CHOICES}:
        bookings = bookings.filter(booking_status=status)
    return render(request, "admin_portal/bookings.html", {"bookings": bookings, "query": query, "status_filter": status, "status_choices": Booking.STATUS_CHOICES})


@admin_required
def audit_logs(request):
    logs = AuditLog.objects.select_related("user").order_by("-created_at")
    search = request.GET.get("search", "").strip()
    action = request.GET.get("action", "").strip()
    selected_date = request.GET.get("date", "").strip()
    if search:
        logs = logs.filter(Q(user__email__icontains=search) | Q(user__full_name__icontains=search) | Q(description__icontains=search) | Q(entity_type__icontains=search))
    if action:
        logs = logs.filter(action=action)
    if selected_date:
        try:
            logs = logs.filter(created_at__date=date_type.fromisoformat(selected_date))
        except ValueError:
            selected_date = ""
    actions = AuditLog.objects.values_list("action", flat=True).distinct().order_by("action")
    return render(request, "admin_portal/audit_logs.html", {"logs": logs, "actions": actions, "search": search, "selected_action": action, "selected_date": selected_date})
