from datetime import date

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.permissions import student_required
from apps.bookings.models import Booking, BookingSlot
from apps.bookings.services import cancel_student_booking, create_student_booking
from apps.sports.models import Sport


def open_slots():
    now = timezone.localtime()
    return (
        BookingSlot.objects
        .select_related("facility", "facility__sport")
        .filter(status="Available", facility__status="Available", booking_date__gte=now.date())
        .exclude(booking_date=now.date(), start_time__lte=now.time())
        .order_by("booking_date", "start_time", "facility__facility_name")
    )


def own_bookings(user):
    return (
        Booking.objects
        .select_related("slot", "slot__facility", "slot__facility__sport")
        .filter(user=user)
        .order_by("-created_at")
    )


@student_required
def dashboard_view(request):
    slots = open_slots()
    bookings = own_bookings(request.user)
    return render(request, "student/dashboard.html", {
        "slots": slots[:5],
        "slot_count": slots.count(),
        "bookings": bookings[:5],
        "booking_count": bookings.count(),
        "pending_count": bookings.filter(booking_status="Pending").count(),
        "approved_count": bookings.filter(booking_status="Approved").count(),
    })


@student_required
def slots_view(request):
    selected_sport = request.GET.get("sport", "").strip()
    selected_date = request.GET.get("date", "").strip()
    slots = open_slots()

    # ORM filtering is parameterized (safe from SQL injection).
    if selected_sport.isdigit():
        slots = slots.filter(facility__sport_id=int(selected_sport))

    # Ignore a malformed date instead of crashing.
    try:
        slots = slots.filter(booking_date=date.fromisoformat(selected_date))
    except ValueError:
        selected_date = ""

    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "student/slots.html", {
        "page": Paginator(slots, 15).get_page(request.GET.get("page")),
        "sports": Sport.objects.order_by("sport_name"),
        "selected_sport": selected_sport,
        "selected_date": selected_date,
        "query": query.urlencode(),
    })


@student_required
def history_view(request):
    page = Paginator(own_bookings(request.user), 15).get_page(request.GET.get("page"))
    return render(request, "student/history.html", {"page": page})


@student_required
@require_POST
def book_slot_view(request, slot_id):
    try:
        booking = create_student_booking(user=request.user, slot_id=slot_id, request=request)
        messages.success(
            request,
            f"Booking #{booking.booking_id} submitted for {booking.slot.facility.facility_name} "
            f"on {booking.slot.booking_date} ({booking.slot.start_time} - {booking.slot.end_time})."
        )
    except ValidationError as exc:
        messages.error(request, exc.message)

    return redirect("student:dashboard")


@student_required
@require_POST
def cancel_booking_view(request, booking_id):
    try:
        booking = cancel_student_booking(user=request.user, booking_id=booking_id, request=request)
        messages.success(request, f"Booking #{booking.booking_id} has been cancelled.")
    except PermissionDenied:
        raise
    except ValidationError as exc:
        messages.error(request, exc.message)

    return redirect("student:dashboard")
