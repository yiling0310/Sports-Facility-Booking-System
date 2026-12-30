"""Sample sports, facilities and time slots. Safe to run more than once."""
from datetime import time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Role, User

from apps.audit_logs.utils import log_action
from apps.bookings.models import Booking, BookingSlot
from apps.sports.models import Facility, Sport

DATA = {
    "Badminton": [("Badminton Court A", "Sports Hall, Level 1", 4), ("Badminton Court B", "Sports Hall, Level 1", 4)],
    "Basketball": [("Basketball Court", "Outdoor Sports Complex", 10)],
    "Futsal": [("Futsal Court", "Sports Complex, Ground Floor", 10)],
    "Volleyball": [("Volleyball Court", "Sports Hall, Level 2", 12)],
}
HOURS = [(9, 11), (11, 13), (14, 16), (16, 18), (20, 22)]
# Fictional people only. They get no usable password, so nobody can log in as them.
STUDENTS = [("DEMO001", "Aina Demo"), ("DEMO002", "Wei Jie Demo"), ("DEMO003", "Kavitha Demo"),
            ("DEMO004", "Daniel Demo"), ("DEMO005", "Siti Demo")]
STATUSES = ["Pending", "Approved", "Approved", "Rejected", "Cancelled", "Pending", "Approved", "Pending"]


def demo_user(email, full_name, role_name, student_id=None):
    user = User.objects.filter(email=email).first()
    if user:
        return user
    role, _ = Role.objects.get_or_create(role_name=role_name)
    return User.objects.create_user(email=email, password=None, full_name=full_name,
                                    role=role, student_id=student_id)


def add_bookings():
    staff = demo_user("demo.staff@example.com", "Demo Staff", "Staff")
    students = [demo_user(f"{sid.lower()}@example.com", name, "Student", sid) for sid, name in STUDENTS]
    if Booking.objects.filter(user__in=students).exists():
        return 0
    free = BookingSlot.objects.filter(
        booking_date__gt=timezone.localdate(), status="Available", bookings__isnull=True,
    ).order_by("booking_date", "start_time", "facility_id")
    added = 0
    for index, (slot, status) in enumerate(zip(free[:len(STATUSES)], STATUSES)):
        Booking.objects.create(
            user=students[index % len(students)], slot=slot, booking_status=status,
            approved_by=staff if status == "Approved" else None,
            cancelled_at=timezone.now() if status == "Cancelled" else None)
        added += 1
    return added


class Command(BaseCommand):
    help = "Add sample sports, facilities and time slots for the next 7 days."

    def handle(self, *args, **options):
        added = 0
        today = timezone.localdate()
        for sport_name, facilities in DATA.items():
            sport, _ = Sport.objects.get_or_create(
                sport_name=sport_name, defaults={"description": f"{sport_name} facilities"})
            for name, location, capacity in facilities:
                facility, _ = Facility.objects.get_or_create(
                    facility_name=name, sport=sport,
                    defaults={"location": location, "capacity": capacity})
                for day in range(1, 8):
                    for start, end in HOURS:
                        _, created = BookingSlot.objects.get_or_create(
                            facility=facility, booking_date=today + timedelta(days=day),
                            start_time=time(start), defaults={"end_time": time(end)})
                        added += created
        booked = add_bookings()
        # Booked slots must not show as free to students.
        BookingSlot.objects.filter(
            bookings__booking_status__in=["Pending", "Approved"]).update(status="Unavailable")
        log_action(action="SAMPLE_DATA_LOADED", entity_type="Booking_Slot",
                   description=f"Sample data command added {added} slots and {booked} bookings.")
        self.stdout.write(self.style.SUCCESS(f"Done. Added {added} time slots and {booked} bookings."))
