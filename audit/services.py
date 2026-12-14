from .models import AuditLog


def get_client_ip(request):
    if not request:
        return None
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


class AuditService:
    """Central service for recording tamper-resistant audit entries."""

    @staticmethod
    def log(user, action, target=None, target_label='', details=None, request=None):
        target_model = target.__class__.__name__ if target is not None else ''
        target_id = str(getattr(target, 'pk', '') or '')
        if not target_label and target is not None:
            target_label = str(target)

        return AuditLog.objects.create(
            user=user if getattr(user, 'is_authenticated', False) else None,
            action=action,
            target_model=target_model,
            target_id=target_id,
            target_label=target_label[:255],
            details=details or {},
            ip_address=get_client_ip(request),
        )

