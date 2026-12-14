from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from audit.services import get_client_ip
from cards.models import Card
from cards.services import CardService
from .models import VerificationLog


def verify_public(request, token):
    """Public mobile-friendly verification page (no login required)."""
    CardService.sync_expired_cards()
    card = (
        Card.objects.select_related('holder', 'card_type')
        .prefetch_related('accreditation_classes')
        .filter(verification_token=token)
        .first()
    )

    if card is None or card.status == Card.STATUS_DRAFT:
        result_status = 'invalid'
        card_obj = None
    else:
        result_status = card.effective_status
        card_obj = card

    VerificationLog.objects.create(
        card=card_obj,
        token_checked=token[:100],
        result_status=result_status,
        ip_address=get_client_ip(request),
        user_agent=(request.META.get('HTTP_USER_AGENT') or '')[:512],
    )

    status_meta = {
        'active': {
            'badge_class': 'badge-active',
            'title_ar': 'بطاقة سارية ومعتمدة',
            'title_en': 'VALID & ACTIVE CARD',
            'desc_ar': 'هذه البطاقة صادرة ومعتمدة وسارية المفعول حسب سجلات النظام.',
        },
        'expired': {
            'badge_class': 'badge-expired',
            'title_ar': 'بطاقة منتهية الصلاحية',
            'title_en': 'EXPIRED CARD',
            'desc_ar': 'انتهت مدة صلاحية هذه البطاقة ويلزم تجديدها.',
        },
        'suspended': {
            'badge_class': 'badge-suspended',
            'title_ar': 'بطاقة موقوفة مؤقتًا',
            'title_en': 'SUSPENDED CARD',
            'desc_ar': 'تم إيقاف هذه البطاقة مؤقتًا من قبل الجهة المصدرة.',
        },
        'revoked': {
            'badge_class': 'badge-revoked',
            'title_ar': 'بطاقة ملغاة',
            'title_en': 'REVOKED CARD',
            'desc_ar': 'تم إلغاء هذه البطاقة نهائيًا ولا يعتد بها.',
        },
        'invalid': {
            'badge_class': 'badge-invalid',
            'title_ar': 'بطاقة غير صالحة أو غير مسجلة',
            'title_en': 'INVALID VERIFICATION TOKEN',
            'desc_ar': 'رمز التحقق غير مطابق لأي بطاقة صادرة في قاعدة البيانات.',
        },
    }[result_status]

    return render(
        request,
        'verification/verify_public.html',
        {
            'card': card_obj,
            'result_status': result_status,
            'status_meta': status_meta,
            'token': token,
        },
    )


@login_required
def verification_lookup(request):
    """Internal dashboard lookup by QR token, full URL, or serial number."""
    query = request.GET.get('q', '').strip()
    matched_card = None
    searched = False

    if query:
        searched = True
        token_candidate = query.rstrip('/').split('/')[-1] if '/verify/' in query else query
        matched_card = (
            Card.objects.select_related('holder', 'card_type')
            .prefetch_related('accreditation_classes')
            .filter(verification_token=token_candidate)
            .first()
            or Card.objects.select_related('holder', 'card_type')
            .prefetch_related('accreditation_classes')
            .filter(serial_number__iexact=query)
            .first()
        )
        if matched_card and request.GET.get('open') == '1':
            return redirect('verification:verify_public', token=matched_card.verification_token)

    recent_logs = VerificationLog.objects.select_related('card', 'card__holder').order_by('-checked_at')[:15]
    return render(
        request,
        'verification/lookup.html',
        {
            'query': query,
            'matched_card': matched_card,
            'searched': searched,
            'recent_logs': recent_logs,
        },
    )
