from datetime import timedelta
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import require_perm, user_has_perm
from audit.services import AuditService
from dashboard.models import SystemSettings
from holders.models import CardHolder
from printing.services import CardRenderPayload, CardRenderService
from .forms import CardEditForm, CardRenewForm, CardWizardForm
from .models import AccreditationClass, Card, CardType
from .services import CardService


@login_required
def card_list(request):
    if not (
        user_has_perm(request.user, 'issue_cards')
        or user_has_perm(request.user, 'edit_cards')
        or user_has_perm(request.user, 'print_cards')
        or user_has_perm(request.user, 'view_reports')
    ):
        return render(request, 'errors/403.html', status=403)

    CardService.sync_expired_cards()
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    card_type_id = request.GET.get('card_type', '').strip()

    qs = Card.objects.select_related('holder', 'card_type').prefetch_related('accreditation_classes')
    if q:
        qs = qs.filter(
            Q(serial_number__icontains=q)
            | Q(holder__full_name_ar__icontains=q)
            | Q(holder__full_name_en__icontains=q)
            | Q(holder__national_id__icontains=q)
        )
    if status:
        qs = qs.filter(status=status)
    if card_type_id.isdigit():
        qs = qs.filter(card_type_id=int(card_type_id))

    paginator = Paginator(qs.order_by('-created_at'), 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'cards/card_list.html',
        {
            'page_obj': page_obj,
            'q': q,
            'status': status,
            'card_type_id': card_type_id,
            'status_choices': Card.STATUS_CHOICES,
            'card_types': CardType.objects.filter(is_active=True),
        },
    )


@require_perm('issue_cards')
def card_wizard(request):
    sys_settings = SystemSettings.get_solo()
    today = timezone.localdate()
    default_expiry = today + timedelta(days=sys_settings.default_validity_days or 365)
    preselected_holder = request.GET.get('holder', '')

    if request.method == 'POST':
        form = CardWizardForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            action_mode = request.POST.get('submit_mode', 'issue')
            card = CardService.issue_card(
                holder=cd['holder'],
                card_type=cd['card_type'],
                classes_qs=cd['accreditation_classes'],
                issue_date=cd['issue_date'],
                expiry_date=cd['expiry_date'],
                user=request.user,
                notes=cd.get('notes', ''),
                as_draft=(action_mode == 'draft'),
                request=request,
            )
            if action_mode == 'draft':
                messages.success(request, f'تم حفظ البطاقة كمسودة برقم "{card.serial_number}".')
            else:
                messages.success(request, f'تم إصدار البطاقة بنجاح بالرقم التسلسلي "{card.serial_number}".')
            return redirect('cards:detail', pk=card.pk)
    else:
        initial = {
            'issue_date': today,
            'expiry_date': default_expiry,
        }
        if preselected_holder.isdigit():
            initial['holder'] = int(preselected_holder)
        first_type = CardType.objects.filter(is_active=True).first()
        if first_type:
            initial['card_type'] = first_type.pk
        form = CardWizardForm(initial=initial)

    holders_qs = CardHolder.objects.filter(is_archived=False).order_by('-created_at')
    holders_json = [
        {
            'id': h.pk,
            'name_ar': h.full_name_ar,
            'name_en': h.full_name_en,
            'national_id': h.national_id,
            'blood_group': h.blood_group,
            'gender': h.gender_display_card,
            'dob': h.date_of_birth.strftime('%Y-%m-%d'),
            'address': h.address,
            'photo_url': h.photo.url if h.photo else '',
        }
        for h in holders_qs
    ]

    return render(
        request,
        'cards/wizard.html',
        {
            'form': form,
            'holders_json': json.dumps(holders_json, ensure_ascii=False),
            'classes_list': AccreditationClass.objects.order_by('display_order'),
            'default_validity_days': sys_settings.default_validity_days or 365,
            'serial_preview': CardService.generate_serial_number(),
        },
    )


@require_POST
@require_perm('issue_cards')
def card_live_preview_api(request):
    """Generates live Front/Back preview PNGs without persisting or issuing any card."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

    holder_id = data.get('holder_id')
    if not holder_id:
        return JsonResponse({'error': 'يرجى اختيار حامل البطاقة أولاً'}, status=400)

    holder = get_object_or_404(CardHolder, pk=holder_id)
    class_ids = data.get('class_ids') or []
    classes = list(
        AccreditationClass.objects.filter(pk__in=class_ids).order_by('display_order').values_list('code', flat=True)
    )
    serial_preview = data.get('serial_preview') or CardService.generate_serial_number()
    sys_settings = SystemSettings.get_solo()

    verify_url = request.build_absolute_uri(reverse('verification:verify_public', kwargs={'token': 'PREVIEW-TOKEN'}))
    payload = CardRenderPayload(
        name_en=holder.full_name_en,
        name_ar=holder.full_name_ar,
        classes=classes,
        blood_group=holder.blood_group,
        gender=holder.gender_display_card,
        dob=holder.date_of_birth.strftime('%Y-%m-%d'),
        address=holder.address,
        issue_date=data.get('issue_date') or timezone.localdate().strftime('%Y-%m-%d'),
        expiry_date=data.get('expiry_date') or (timezone.localdate() + timedelta(days=365)).strftime('%Y-%m-%d'),
        serial_number=serial_preview,
        verification_url=verify_url,
        photo_path=holder.photo.path if holder.photo else None,
        signature_path=holder.signature.path if holder.signature else None,
        highlight_classes=sys_settings.highlight_back_classes,
    )
    renderer = CardRenderService()
    previews = renderer.render_preview_base64(payload)
    return JsonResponse(previews)


@login_required
def card_detail(request, pk):
    CardService.sync_expired_cards()
    card = get_object_or_404(
        Card.objects.select_related('holder', 'card_type', 'issued_by', 'replaced_card').prefetch_related(
            'accreditation_classes', 'verification_logs'
        ),
        pk=pk,
    )
    renew_form = CardRenewForm(
        initial={'new_expiry_date': max(card.expiry_date, timezone.localdate()) + timedelta(days=365)}
    )
    return render(
        request,
        'cards/card_detail.html',
        {
            'card': card,
            'renew_form': renew_form,
            'recent_verifications': card.verification_logs.order_by('-checked_at')[:10],
        },
    )


@require_perm('edit_cards')
def card_edit(request, pk):
    card = get_object_or_404(Card, pk=pk)
    if card.status == Card.STATUS_REVOKED:
        messages.error(request, 'لا يمكن تعديل بطاقة ملغاة.')
        return redirect('cards:detail', pk=card.pk)

    if request.method == 'POST':
        form = CardEditForm(request.POST, instance=card)
        if form.is_valid():
            updated = form.save()
            AuditService.log(
                user=request.user,
                action='card_updated',
                target=updated,
                target_label=updated.serial_number,
                request=request,
            )
            messages.success(request, 'تم تحديث بيانات البطاقة بنجاح.')
            return redirect('cards:detail', pk=updated.pk)
    else:
        form = CardEditForm(instance=card)

    return render(request, 'cards/card_edit.html', {'form': form, 'card': card})


@require_POST
@require_perm('issue_cards')
def card_activate_draft(request, pk):
    card = get_object_or_404(Card, pk=pk)
    try:
        CardService.activate_draft(card, user=request.user, request=request)
        messages.success(request, 'تم اعتماد وإصدار البطاقة بنجاح.')
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect('cards:detail', pk=card.pk)


@require_POST
@require_perm('renew_cards')
def card_renew(request, pk):
    card = get_object_or_404(Card, pk=pk)
    form = CardRenewForm(request.POST)
    if form.is_valid():
        try:
            CardService.renew_card(
                card,
                new_expiry_date=form.cleaned_data['new_expiry_date'],
                user=request.user,
                reason=form.cleaned_data.get('reason', ''),
                request=request,
            )
            messages.success(request, 'تم تجديد البطاقة بنجاح.')
        except ValueError as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, 'يرجى إدخال تاريخ انتهاء صحيح.')
    return redirect('cards:detail', pk=card.pk)


@require_POST
@require_perm('suspend_cards')
def card_suspend(request, pk):
    card = get_object_or_404(Card, pk=pk)
    reason = request.POST.get('reason', '').strip() or 'إيقاف إداري'
    try:
        CardService.suspend_card(card, reason=reason, user=request.user, request=request)
        messages.warning(request, 'تم إيقاف البطاقة مؤقتًا.')
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect('cards:detail', pk=card.pk)


@require_POST
@require_perm('suspend_cards')
def card_reactivate(request, pk):
    card = get_object_or_404(Card, pk=pk)
    try:
        CardService.reactivate_card(card, user=request.user, request=request)
        messages.success(request, 'تمت إعادة تفعيل البطاقة.')
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect('cards:detail', pk=card.pk)


@require_POST
@require_perm('revoke_cards')
def card_revoke(request, pk):
    card = get_object_or_404(Card, pk=pk)
    reason = request.POST.get('reason', '').strip() or 'إلغاء نهائي'
    CardService.revoke_card(card, reason=reason, user=request.user, request=request)
    messages.error(request, 'تم إلغاء البطاقة نهائيًا.')
    return redirect('cards:detail', pk=card.pk)


@require_POST
@require_perm('issue_cards')
def card_replace(request, pk):
    card = get_object_or_404(Card, pk=pk)
    reason = request.POST.get('reason', '').strip() or 'فقدان / تلف البطاقة'
    try:
        new_card = CardService.replace_card(card, reason=reason, user=request.user, request=request)
        messages.success(request, f'تم إلغاء البطاقة السابقة وإصدار بدل فاقد بالرقم "{new_card.serial_number}".')
        return redirect('cards:detail', pk=new_card.pk)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect('cards:detail', pk=card.pk)
