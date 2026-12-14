from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from accounts.permissions import require_perm
from audit.services import AuditService
from cards.models import Card
from cards.services import CardService
from dashboard.models import SystemSettings
from .services import CardRenderService


def _build_verification_url(request, token: str) -> str:
    base = getattr(settings, 'SITE_URL', '').rstrip('/')
    path = reverse('verification:verify_public', kwargs={'token': token})
    if base:
        return f'{base}{path}'
    return request.build_absolute_uri(path)


@require_perm('print_cards')
def print_preview(request, pk):
    CardService.sync_expired_cards()
    card = get_object_or_404(Card.objects.select_related('holder', 'card_type'), pk=pk)
    sys_settings = SystemSettings.get_solo()
    renderer = CardRenderService()
    verify_url = _build_verification_url(request, card.verification_token)
    payload = renderer.payload_from_card(
        card,
        verification_url=verify_url,
        highlight_classes=sys_settings.highlight_back_classes,
    )
    previews = renderer.render_preview_base64(payload)

    return render(
        request,
        'printing/print_preview.html',
        {
            'card': card,
            'front_preview': previews['front'],
            'back_preview': previews['back'],
            'verify_url': verify_url,
        },
    )


@require_perm('print_cards')
def download_pdf(request, pk):
    card = get_object_or_404(Card.objects.select_related('holder', 'card_type'), pk=pk)
    sys_settings = SystemSettings.get_solo()
    renderer = CardRenderService()
    verify_url = _build_verification_url(request, card.verification_token)
    payload = renderer.payload_from_card(
        card,
        verification_url=verify_url,
        highlight_classes=sys_settings.highlight_back_classes,
    )
    pdf_bytes = renderer.generate_pdf(payload)

    card.print_count += 1
    card.save(update_fields=['print_count', 'updated_at'])

    AuditService.log(
        user=request.user,
        action='card_reprinted',
        target=card,
        target_label=card.serial_number,
        details={'print_count': card.print_count},
        request=request,
    )

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{card.serial_number}.pdf"'
    return response
