from datetime import timedelta
from pathlib import Path
import sys
import django
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.permissions import require_perm
from audit.models import AuditLog
from audit.services import AuditService
from cards.models import Card
from cards.services import CardService
from holders.models import CardHolder
from verification.models import VerificationLog
from .forms import SystemSettingsForm
from .models import SystemSettings


@login_required
def home(request):
    CardService.sync_expired_cards()
    today = timezone.localdate()
    expiring_threshold = today + timedelta(days=30)

    stats = {
        'total_holders': CardHolder.objects.filter(is_archived=False).count(),
        'total_cards': Card.objects.count(),
        'active_cards': Card.objects.filter(status=Card.STATUS_ACTIVE).count(),
        'expired_cards': Card.objects.filter(status=Card.STATUS_EXPIRED).count(),
        'suspended_cards': Card.objects.filter(status=Card.STATUS_SUSPENDED).count(),
        'revoked_cards': Card.objects.filter(status=Card.STATUS_REVOKED).count(),
        'expiring_soon': Card.objects.filter(
            status=Card.STATUS_ACTIVE,
            expiry_date__gte=today,
            expiry_date__lte=expiring_threshold,
        ).count(),
    }

    recent_audits = AuditLog.objects.select_related('user').order_by('-created_at')[:10]
    recent_verifications = VerificationLog.objects.select_related('card', 'card__holder').order_by('-checked_at')[:8]

    return render(
        request,
        'dashboard/home.html',
        {
            'stats': stats,
            'recent_audits': recent_audits,
            'recent_verifications': recent_verifications,
        },
    )


@require_perm('manage_accounts')
def system_settings_view(request):
    obj = SystemSettings.get_solo()
    if request.method == 'POST':
        form = SystemSettingsForm(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            form.save()
            AuditService.log(
                user=request.user,
                action='settings_updated',
                target=obj,
                target_label='إعدادات النظام',
                request=request,
            )
            messages.success(request, 'تم حفظ إعدادات النظام بنجاح.')
            return redirect('dashboard:settings')
    else:
        form = SystemSettingsForm(instance=obj)

    db_cfg = settings.DATABASES['default']
    is_sqlite = 'sqlite' in db_cfg.get('ENGINE', '')
    db_path = Path(db_cfg.get('NAME', '')) if is_sqlite else None
    db_size_kb = round(db_path.stat().st_size / 1024, 1) if (db_path and db_path.exists()) else None

    system_info = {
        'python_version': sys.version.split()[0],
        'django_version': django.get_version(),
        'db_engine': db_cfg.get('ENGINE', '').split('.')[-1],
        'is_sqlite': is_sqlite,
        'db_size_kb': db_size_kb,
        'debug': settings.DEBUG,
        'media_root': str(settings.MEDIA_ROOT),
    }

    return render(
        request,
        'dashboard/settings.html',
        {
            'form': form,
            'settings_obj': obj,
            'system_info': system_info,
        },
    )


@require_perm('manage_accounts')
def download_sqlite_backup(request):
    db_cfg = settings.DATABASES['default']
    if 'sqlite' not in db_cfg.get('ENGINE', ''):
        raise Http404('النسخ الاحتياطي المباشر متاح فقط لقاعدة بيانات SQLite.')
    db_path = Path(db_cfg['NAME'])
    if not db_path.exists():
        raise Http404('ملف قاعدة البيانات غير موجود.')
    timestamp = timezone.now().strftime('%Y%m%d_%H%M')
    return FileResponse(
        open(db_path, 'rb'),
        as_attachment=True,
        filename=f'card_system_backup_{timestamp}.sqlite3',
    )
