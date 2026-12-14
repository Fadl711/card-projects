from accounts.permissions import PERM_CODES, user_has_perm
from .models import SystemSettings


def system_settings(request):
    try:
        site_settings = SystemSettings.get_solo()
    except Exception:
        site_settings = None

    perms = {}
    if getattr(request, 'user', None) and request.user.is_authenticated:
        perms = {code: user_has_perm(request.user, code) for code in PERM_CODES}

    return {
        'site_settings': site_settings,
        'perms_map': perms,
    }

