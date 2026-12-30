from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit_logs.utils import log_action
from apps.bookings.models import Booking, BookingSlot


def has_started(slot):
    now = timezone.localtime()
    return (slot.booking_date, slot.start_time) <= (now.date(), now.time())


@transaction.atomic
def create_student_booking(*, user, slot_id, request=None):
    # Lock the slot row in MySQL so two students cannot book it at the exact same second
    slot = (
        BookingSlot.objects
        .select_for_update()
        .select_related("facility", "facility__sport")
        .filter(slot_id=slot_id)
        .first()
    )

    if not slot:
        raise ValidationError("Selected time slot does not exist.")

    if slot.status != "Available" or slot.facility.status != "Available":
        raise ValidationError("This facility or time slot is currently unavailable.")

    if has_started(slot):
        raise ValidationError("You cannot book a time slot in the past.")

    # Block double bookings if an active Pending or Approved booking already exists for this slot
    already_booked = Booking.objects.filter(
        slot=slot,
        booking_status__in=["Pending", "Approved"]
    ).exists()

    if already_booked:
        raise ValidationError("This time slot has already been booked by another student.")

    # Prevent the same student from booking two overlapping slots on the same date/time
    overlapping = Booking.objects.filter(
        user=user,
        booking_status__in=["Pending", "Approved"],
        slot__booking_date=slot.booking_date,
        slot__start_time__lt=slot.end_time,
        slot__end_time__gt=slot.start_time,
    ).exists()

    if overlapping:
        raise ValidationError("You already have an active booking during this date and time.")

    booking = Booking.objects.create(
        user=user,
        slot=slot,
        booking_status="Pending",
    )

    # Mark slot unavailable while pending/approved
    slot.status = "Unavailable"
    slot.save(update_fields=["status"])

    log_action(
        user=user,
        action="BOOKING_CREATED",
        entity_type="Booking",
        entity_id=booking.booking_id,
        description=f"Requested {slot.facility.facility_name} on {slot.booking_date} ({slot.start_time}-{slot.end_time})",
        request=request,
    )

    return booking


def cancel_student_booking(*, user, booking_id, request=None):
    # Check ownership BEFORE starting the atomic transaction so failed audit logs are never rolled back
    booking_check = Booking.objects.filter(booking_id=booking_id).first()
    if not booking_check:
        raise ValidationError("Booking record not found.")

    if booking_check.user_id != user.user_id:
        log_action(
            user=user,
            action="IDOR_CANCEL_BLOCKED",
            entity_type="Booking",
            entity_id=booking_check.booking_id,
            description=f"Blocked attempt to cancel booking owned by user_id={booking_check.user_id}",
            request=request,
        )
        raise PermissionDenied("You are not allowed to cancel another student's booking.")

    with transaction.atomic():
        booking = (
            Booking.objects
            .select_for_update()
            .select_related("slot", "slot__facility")
            .get(booking_id=booking_id)
        )

        if booking.booking_status not in ["Pending", "Approved"]:
            raise ValidationError("Only Pending or Approved bookings can be cancelled.")

        if has_started(booking.slot):
            raise ValidationError("A booking that has already started cannot be cancelled.")

        booking.booking_status = "Cancelled"
        booking.cancelled_at = timezone.now()
        booking.save(update_fields=["booking_status", "cancelled_at"])

        # Free the slot back up for other students
        slot = booking.slot
        slot.status = "Available"
        slot.save(update_fields=["status"])

        log_action(
            user=user,
            action="BOOKING_CANCELLED",
            entity_type="Booking",
            entity_id=booking.booking_id,
            description=f"Cancelled booking #{booking.booking_id} for {slot.facility.facility_name}",
            request=request,
        )

        return booking
