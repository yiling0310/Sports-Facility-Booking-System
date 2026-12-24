
from django.db import models
from django.conf import settings
from django.utils import timezone


class AuditLog(models.Model):

    log_id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )

    action = models.CharField(
        max_length=100
    )

    entity_type = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )

    entity_id = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    description = models.TextField(
        null=True,
        blank=True
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        default=timezone.now
    )

    class Meta:
        db_table = 'Audit_Logs'
        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=['user', 'created_at'],
                name='idx_audit_user_date'
            ),
            models.Index(
                fields=['action'],
                name='idx_audit_action'
            ),
            models.Index(
                fields=['entity_type', 'entity_id'],
                name='idx_audit_entity'
            ),
        ]

    def __str__(self):
        return f'{self.action} - {self.created_at}'
