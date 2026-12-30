from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.permissions import student_required
from apps.bookings.models import Booking, BookingSlot
from apps.bookings.services import cancel_student_booking, create_student_booking
from apps.sports.models import Facility, Sport


@student_required
def dashboard_view(request):
    selected_sport = request.GET.get("sport", "").strip()
    selected_date = request.GET.get("date", "").strip()

    sports = Sport.objects.all().order_by("sport_name")
    facilities = Facility.objects.select_related("sport").filter(status="Available").order_by("sport__sport_name", "facility_name")

    slots = (
        BookingSlot.objects
        .select_related("facility", "facility__sport")
        .filter(
            status="Available",
            facility__status="Available",
            booking_date__gte=timezone.localdate(),
        )
        .order_by("booking_date", "start_time")
    )

    # Parameterized ORM filtering (safe from SQL injection)
    if selected_sport.isdigit():
        slots = slots.filter(facility__sport_id=int(selected_sport))
        facilities = facilities.filter(sport_id=int(selected_sport))

    if selected_date:
        slots = slots.filter(booking_date=selected_date)

    my_bookings = (
        Booking.objects
        .select_related("slot", "slot__facility", "slot__facility__sport")
        .filter(user=request.user)
        .order_by("-created_at")
    )

    context = {
        "sports": sports,
        "facilities": facilities,
        "slots": slots,
        "my_bookings": my_bookings,
        "selected_sport": selected_sport,
        "selected_date": selected_date,
    }
    return render(request, "student/dashboard.html", context)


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
