from apps.audit_logs.models import AuditLog


def get_client_ip(request):
    """Return the direct client IP. Do not trust forwarded headers by default."""
    if not request:
        return None
    return request.META.get("REMOTE_ADDR")


def log_action(*, action, user=None, entity_type=None, entity_id=None,
               description=None, request=None):
    """Create an audit record without allowing logging failure to break a user action."""
    try:
        return AuditLog.objects.create(
            user=user if getattr(user, "is_authenticated", False) else None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            ip_address=get_client_ip(request),
        )
    except Exception:
        # In production, send this exception to the configured application logger.
        return None
