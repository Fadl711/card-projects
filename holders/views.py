from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import require_perm
from audit.services import AuditService
from .forms import CardHolderForm
from .models import CardHolder


@require_perm('view_holders')
def holder_list(request):
    q = request.GET.get('q', '').strip()
    archived = request.GET.get('archived', '0')
    gender = request.GET.get('gender', '').strip()
    sort = request.GET.get('sort', '-created_at')

    allowed_sorts = {'-created_at', 'created_at', 'full_name_ar', 'full_name_en', 'national_id'}
    if sort not in allowed_sorts:
        sort = '-created_at'

    qs = CardHolder.objects.all()
    if archived == '1':
        qs = qs.filter(is_archived=True)
    elif archived == 'all':
        pass
    else:
        qs = qs.filter(is_archived=False)

    if gender in ('M', 'F'):
        qs = qs.filter(gender=gender)

    if q:
        qs = qs.filter(
            Q(full_name_ar__icontains=q)
            | Q(full_name_en__icontains=q)
            | Q(national_id__icontains=q)
            | Q(nationality__icontains=q)
        )

    qs = qs.order_by(sort)
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'holders/holder_list.html',
        {
            'page_obj': page_obj,
            'q': q,
            'archived': archived,
            'gender': gender,
            'sort': sort,
        },
    )


@require_perm('add_holders')
def holder_create(request):
    if request.method == 'POST':
        form = CardHolderForm(request.POST, request.FILES)
        if form.is_valid():
            holder = form.save(commit=False)
            holder.created_by = request.user
            holder.save()
            AuditService.log(
                user=request.user,
                action='holder_created',
                target=holder,
                target_label=f'{holder.full_name_ar} ({holder.national_id})',
                request=request,
            )
            messages.success(request, f'تمت إضافة "{holder.full_name_ar}" بنجاح.')
            return redirect('holders:detail', pk=holder.pk)
    else:
        form = CardHolderForm()

    return render(request, 'holders/holder_form.html', {'form': form, 'is_edit': False})


@require_perm('view_holders')
def holder_detail(request, pk):
    holder = get_object_or_404(CardHolder, pk=pk)
    cards = holder.cards.select_related('card_type').prefetch_related('accreditation_classes').order_by('-created_at')
    return render(request, 'holders/holder_detail.html', {'holder': holder, 'cards': cards})


@require_perm('edit_holders')
def holder_edit(request, pk):
    holder = get_object_or_404(CardHolder, pk=pk)
    if request.method == 'POST':
        form = CardHolderForm(request.POST, request.FILES, instance=holder)
        if form.is_valid():
            holder = form.save()
            AuditService.log(
                user=request.user,
                action='holder_updated',
                target=holder,
                target_label=f'{holder.full_name_ar} ({holder.national_id})',
                request=request,
            )
            messages.success(request, f'تم تحديث بيانات "{holder.full_name_ar}" بنجاح.')
            return redirect('holders:detail', pk=holder.pk)
    else:
        form = CardHolderForm(instance=holder)

    return render(request, 'holders/holder_form.html', {'form': form, 'is_edit': True, 'holder': holder})


@require_POST
@require_perm('edit_holders')
def holder_toggle_archive(request, pk):
    holder = get_object_or_404(CardHolder, pk=pk)
    holder.is_archived = not holder.is_archived
    holder.save(update_fields=['is_archived', 'updated_at'])
    action = 'holder_archived' if holder.is_archived else 'holder_restored'
    AuditService.log(
        user=request.user,
        action=action,
        target=holder,
        target_label=f'{holder.full_name_ar} ({holder.national_id})',
        request=request,
    )
    msg = 'تمت أرشفة السجل بنجاح.' if holder.is_archived else 'تمت استعادة السجل من الأرشيف.'
    messages.success(request, msg)
    return redirect('holders:detail', pk=holder.pk)
