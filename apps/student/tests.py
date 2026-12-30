from datetime import date, time, timedelta
from django.test import Client, TestCase
from django.urls import reverse
from apps.accounts.models import Role, User
from apps.audit_logs.models import AuditLog
from apps.bookings.models import Booking, BookingSlot
from apps.sports.models import Facility, Sport

class StudentPortalSecurityTests(TestCase):
    def setUp(self):
        self.student_role, _ = Role.objects.get_or_create(role_name="Student")
        self.staff_role, _ = Role.objects.get_or_create(role_name="Staff")

        self.student_a = User.objects.create_user(
            email="studenta@student.mmu.edu.my",
            password="StrongPassword123!",
            full_name="Student A",
            student_id="1211100001",
            role=self.student_role,
        )
        self.student_b = User.objects.create_user(
            email="studentb@student.mmu.edu.my",
            password="StrongPassword123!",
            full_name="Student B",
            student_id="1211100002",
            role=self.student_role,
        )
        self.staff_user = User.objects.create_user(
            email="staff@mmu.edu.my",
            password="StrongPassword123!",
            full_name="Staff Member",
            role=self.staff_role,
        )

        self.sport = Sport.objects.create(sport_name="Badminton")
        self.facility = Facility.objects.create(
            sport=self.sport,
            facility_name="Badminton Court 1",
            location="Sports Hall",
            capacity=4,
            status="Available",
        )
        self.slot = BookingSlot.objects.create(
            facility=self.facility,
            booking_date=date.today() + timedelta(days=2),
            start_time=time(10, 0),
            end_time=time(12, 0),
            status="Available",
        )
        self.client = Client()

    def test_rbac_blocks_staff_from_student_portal(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse("student:dashboard"))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(AuditLog.objects.filter(action="ACCESS_DENIED").exists())

    def test_student_can_book_and_cancel_own_slot(self):
        self.client.force_login(self.student_a)
        res_book = self.client.post(reverse("student:book_slot", args=[self.slot.slot_id]))
        self.assertEqual(res_book.status_code, 302)
        booking = Booking.objects.get(user=self.student_a, slot=self.slot)
        self.assertEqual(booking.booking_status, "Pending")

        res_cancel = self.client.post(reverse("student:cancel_booking", args=[booking.booking_id]))
        self.assertEqual(res_cancel.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.booking_status, "Cancelled")

    def test_idor_prevents_cancelling_another_students_booking(self):
        self.client.force_login(self.student_a)
        self.client.post(reverse("student:book_slot", args=[self.slot.slot_id]))
        booking = Booking.objects.get(user=self.student_a, slot=self.slot)

        # Student B attempts to cancel Student A's booking
        self.client.force_login(self.student_b)
        response = self.client.post(reverse("student:cancel_booking", args=[booking.booking_id]))
        self.assertEqual(response.status_code, 403)
    
    def test_sql_injection_payload_in_filter_is_safely_ignored(self):
        self.client.force_login(self.student_a)
        response = self.client.get(reverse("student:dashboard"), {"sport": "1 OR 1=1 --"})
        self.assertEqual(response.status_code, 200)

    def test_blocked_cancel_is_still_logged(self):
        booking = Booking.objects.create(user=self.student_a, slot=self.slot)
        self.client.force_login(self.student_b)
        self.client.post(reverse("student:cancel_booking", args=[booking.booking_id]))
        self.assertTrue(AuditLog.objects.filter(action="IDOR_CANCEL_BLOCKED").exists())

    def test_bad_date_filter_does_not_crash(self):
        self.client.force_login(self.student_a)
        response = self.client.get(reverse("student:dashboard"), {"date": "abc"})
        self.assertEqual(response.status_code, 200)

    def test_past_slot_cannot_be_booked_or_cancelled(self):
        self.slot.booking_date = date.today() - timedelta(days=1)
        self.slot.save()
        self.client.force_login(self.student_a)
        self.client.post(reverse("student:book_slot", args=[self.slot.slot_id]))
        self.assertFalse(Booking.objects.exists())
        booking = Booking.objects.create(user=self.student_a, slot=self.slot)
        self.client.post(reverse("student:cancel_booking", args=[booking.booking_id]))
        booking.refresh_from_db()
        self.assertEqual(booking.booking_status, "Pending")

    def test_dashboard_and_view_all_pages_load(self):
        self.client.force_login(self.student_a)
        for name in ("dashboard", "slots", "history"):
            self.assertEqual(self.client.get(reverse(f"student:{name}")).status_code, 200)
