
from django.db import models


class Sport(models.Model):

    sport_id = models.AutoField(primary_key=True)

    sport_name = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'Sports'

    def __str__(self):
        return self.sport_name


class Facility(models.Model):

    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Unavailable', 'Unavailable'),
    ]

    facility_id = models.AutoField(primary_key=True)

    sport = models.ForeignKey(
        Sport,
        on_delete=models.PROTECT,
        related_name='facilities'
    )

    facility_name = models.CharField(max_length=150)

    location = models.CharField(max_length=255)

    capacity = models.PositiveIntegerField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Available'
    )

    class Meta:
        db_table = 'Facilities'

        constraints = [
            models.CheckConstraint(
                condition=models.Q(capacity__gt=0),
                name='check_facility_capacity_positive'
            )
        ]

    def __str__(self):
        return self.facility_name
