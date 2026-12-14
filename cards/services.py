import secrets
from django.db import transaction
from django.utils import timezone

from audit.services import AuditService
from dashboard.models import SystemSettings
from .models import Card


class CardService:
    """Domain service handling card lifecycle, serial uniqueness, and audit logging."""

    @staticmethod
    def generate_serial_number() -> str:
        settings_obj = SystemSettings.get_solo()
        prefix = (settings_obj.serial_prefix or 'RW').strip().upper()
        year = timezone.localdate().strftime('%Y')
        base_prefix = f'{prefix}-{year}-'

        existing_count = Card.objects.filter(serial_number__startswith=base_prefix).count()
        seq = existing_count + 1
        while True:
            candidate = f'{base_prefix}{seq:05d}'
            if not Card.objects.filter(serial_number=candidate).exists():
                return candidate
            seq += 1

    @staticmethod
    def sync_expired_cards() -> int:
        today = timezone.localdate()
        return Card.objects.filter(
            status=Card.STATUS_ACTIVE,
            expiry_date__lt=today,
        ).update(status=Card.STATUS_EXPIRED)

    @classmethod
    @transaction.atomic
    def issue_card(
        cls,
        *,
        holder,
        card_type,
        classes_qs,
        issue_date,
        expiry_date,
        user,
        notes='',
        as_draft=False,
        replaced_card=None,
        request=None,
    ) -> Card:
        serial = cls.generate_serial_number()
        status = Card.STATUS_DRAFT if as_draft else Card.STATUS_ACTIVE
        if not as_draft and expiry_date < timezone.localdate():
            status = Card.STATUS_EXPIRED

        card = Card.objects.create(
            holder=holder,
            card_type=card_type,
            serial_number=serial,
            verification_token=secrets.token_urlsafe(24),
            issue_date=issue_date,
            expiry_date=expiry_date,
            status=status,
            status_reason=notes,
            replaced_card=replaced_card,
            issued_by=user if not as_draft else None,
            issued_at=timezone.now() if not as_draft else None,
        )
        card.accreditation_classes.set(classes_qs)

        AuditService.log(
            user=user,
            action='card_created' if as_draft else 'card_issued',
            target=card,
            target_label=f'{card.serial_number} - {holder.full_name_ar}',
            details={
                'status': card.status,
                'card_type': card_type.code,
                'classes': list(card.accreditation_classes.values_list('code', flat=True)),
            },
            request=request,
        )
        return card

    @staticmethod
    @transaction.atomic
    def activate_draft(card: Card, user, request=None) -> Card:
        if card.status != Card.STATUS_DRAFT:
            raise ValueError('البطاقة ليست في حالة مسودة.')
        card.status = Card.STATUS_EXPIRED if card.expiry_date < timezone.localdate() else Card.STATUS_ACTIVE
        card.issued_by = user
        card.issued_at = timezone.now()
        card.save(update_fields=['status', 'issued_by', 'issued_at', 'updated_at'])
        AuditService.log(
            user=user,
            action='card_issued',
            target=card,
            target_label=f'{card.serial_number} - {card.holder.full_name_ar}',
            request=request,
        )
        return card

    @staticmethod
    @transaction.atomic
    def renew_card(card: Card, new_expiry_date, user, reason='', request=None) -> Card:
        if card.status == Card.STATUS_REVOKED:
            raise ValueError('لا يمكن تجديد بطاقة ملغاة.')
        old_expiry = card.expiry_date.isoformat()
        card.expiry_date = new_expiry_date
        card.status = Card.STATUS_EXPIRED if new_expiry_date < timezone.localdate() else Card.STATUS_ACTIVE
        if reason:
            card.status_reason = reason
        card.save(update_fields=['expiry_date', 'status', 'status_reason', 'updated_at'])
        AuditService.log(
            user=user,
            action='card_renewed',
            target=card,
            target_label=card.serial_number,
            details={'old_expiry': old_expiry, 'new_expiry': new_expiry_date.isoformat()},
            request=request,
        )
        return card

    @staticmethod
    @transaction.atomic
    def suspend_card(card: Card, reason: str, user, request=None) -> Card:
        if card.status == Card.STATUS_REVOKED:
            raise ValueError('لا يمكن إيقاف بطاقة ملغاة نهائيًا.')
        card.status = Card.STATUS_SUSPENDED
        card.status_reason = reason
        card.save(update_fields=['status', 'status_reason', 'updated_at'])
        AuditService.log(
            user=user,
            action='card_suspended',
            target=card,
            target_label=card.serial_number,
            details={'reason': reason},
            request=request,
        )
        return card

    @staticmethod
    @transaction.atomic
    def reactivate_card(card: Card, user, request=None) -> Card:
        if card.status != Card.STATUS_SUSPENDED:
            raise ValueError('البطاقة ليست موقوفة.')
        card.status = Card.STATUS_EXPIRED if card.expiry_date < timezone.localdate() else Card.STATUS_ACTIVE
        card.status_reason = ''
        card.save(update_fields=['status', 'status_reason', 'updated_at'])
        AuditService.log(
            user=user,
            action='card_updated',
            target=card,
            target_label=card.serial_number,
            details={'action': 'reactivated', 'status': card.status},
            request=request,
        )
        return card

    @staticmethod
    @transaction.atomic
    def revoke_card(card: Card, reason: str, user, request=None) -> Card:
        card.status = Card.STATUS_REVOKED
        card.status_reason = reason
        card.save(update_fields=['status', 'status_reason', 'updated_at'])
        AuditService.log(
            user=user,
            action='card_revoked',
            target=card,
            target_label=card.serial_number,
            details={'reason': reason},
            request=request,
        )
        return card

    @classmethod
    @transaction.atomic
    def replace_card(cls, old_card: Card, reason: str, user, request=None) -> Card:
        if old_card.status == Card.STATUS_DRAFT:
            raise ValueError('لا يمكن إصدار بدل فاقد لبطاقة مسودة.')

        old_card.status = Card.STATUS_REVOKED
        old_card.status_reason = f'بدل فاقد: {reason}' if reason else 'تم إصدار بدل فاقد'
        old_card.save(update_fields=['status', 'status_reason', 'updated_at'])

        today = timezone.localdate()
        new_expiry = old_card.expiry_date if old_card.expiry_date > today else today + timezone.timedelta(
            days=old_card.card_type.default_validity_days
        )

        new_card = cls.issue_card(
            holder=old_card.holder,
            card_type=old_card.card_type,
            classes_qs=old_card.accreditation_classes.all(),
            issue_date=today,
            expiry_date=new_expiry,
            user=user,
            notes=f'بدل فاقد عن البطاقة {old_card.serial_number}',
            replaced_card=old_card,
            request=request,
        )

        AuditService.log(
            user=user,
            action='card_replaced',
            target=new_card,
            target_label=f'{old_card.serial_number} -> {new_card.serial_number}',
            details={'old_card': old_card.serial_number, 'new_card': new_card.serial_number, 'reason': reason},
            request=request,
        )
        return new_card

