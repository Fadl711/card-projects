from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.shortcuts import render

SYSTEM_PERMISSIONS = [
    ('view_holders', 'عرض حاملي البطاقات'),
    ('add_holders', 'إضافة حاملي البطاقات'),
    ('edit_holders', 'تعديل حاملي البطاقات'),
    ('issue_cards', 'إصدار البطاقات'),
    ('edit_cards', 'تعديل البطاقات'),
    ('renew_cards', 'تجديد البطاقات'),
    ('suspend_cards', 'إيقاف البطاقات'),
    ('revoke_cards', 'إلغاء البطاقات'),
    ('print_cards', 'طباعة البطاقات وتصدير PDF'),
    ('view_reports', 'عرض التقارير وسجل العمليات'),
    ('manage_accounts', 'إدارة الحسابات والصلاحيات'),
]

PERM_CODES = [code for code, _ in SYSTEM_PERMISSIONS]


def user_has_perm(user, codename: str) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.has_perm(f'accounts.{codename}')


def require_perm(codename: str):
    """Decorator enforcing authentication + granular backend permission check."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not user_has_perm(request.user, codename):
                return render(request, 'errors/403.html', {'required_perm': codename}, status=403)
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def get_system_permission_objects():
    return Permission.objects.filter(
        content_type__app_label='accounts',
        codename__in=PERM_CODES,
    ).order_by('id')

