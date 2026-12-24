
from django.db import models
from django.conf import settings
from django.utils import timezone

from apps.sports.models import Facility


class BookingSlot(models.Model):

    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Unavailable', 'Unavailable'),
    ]

    slot_id = models.AutoField(primary_key=True)

    facility = models.ForeignKey(
        Facility,
        on_delete=models.PROTECT,
        related_name='booking_slots'
    )

    

    booking_date = models.DateField()

    start_time = models.TimeField()

    end_time = models.TimeField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Available'
    )

    class Meta:
        db_table = 'Booking_Slots'
        ordering = ['booking_date', 'start_time']
        indexes = [
    models.Index(
        fields=['facility', 'booking_date'],
        name='idx_slot_facility_date'
    ),
]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    end_time__gt=models.F('start_time')
                ),
                name='check_booking_slot_time'
            )
        ]

    def __str__(self):
        return (
            f'{self.facility.facility_name} - '
            f'{self.booking_date} - '
            f'{self.start_time}'
        )


class Booking(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Cancelled', 'Cancelled'),
    ]

    booking_id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    slot = models.ForeignKey(
        BookingSlot,
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_bookings'
    )

    booking_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(
        default=timezone.now
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        db_table = 'Bookings'
        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=['booking_status'],
                name='idx_booking_status'
            ),
            models.Index(
                fields=['user', 'booking_status'],
                name='idx_booking_user_status'
            ),
        ]

    def __str__(self):
        return f'Booking #{self.booking_id} - {self.booking_status}'
