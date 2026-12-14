from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from accounts.permissions import require_perm
from .models import AuditLog


@require_perm('view_reports')
def audit_list(request):
    qs = AuditLog.objects.select_related('user').all()
    q = request.GET.get('q', '').strip()
    action = request.GET.get('action', '').strip()

    if q:
        qs = qs.filter(
            Q(target_label__icontains=q)
            | Q(target_model__icontains=q)
            | Q(user__username__icontains=q)
        )
    if action:
        qs = qs.filter(action=action)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'audit/audit_list.html',
        {
            'page_obj': page_obj,
            'q': q,
            'action': action,
            'action_choices': AuditLog.ACTION_CHOICES,
        },
    )
