import secrets
from django.conf import settings
from django.db import models
from django.utils import timezone
from holders.models import CardHolder


class CardType(models.Model):
    """Card type catalog (e.g., International Driver Permit)."""

    code = models.CharField(max_length=32, unique=True, verbose_name='الرمز')
    name_ar = models.CharField(max_length=120, verbose_name='الاسم بالعربية')
    name_en = models.CharField(max_length=120, verbose_name='الاسم بالإنجليزية')
    default_validity_days = models.PositiveIntegerField(default=365, verbose_name='الصلاحية الافتراضية (أيام)')
    is_active = models.BooleanField(default=True, verbose_name='نشط')

    class Meta:
        ordering = ['name_en']
        verbose_name = 'نوع بطاقة'
        verbose_name_plural = 'أنواع البطاقات'

    def __str__(self):
        return f'{self.name_ar} — {self.name_en}'


class AccreditationClass(models.Model):
    """Accreditation / vehicle categories printed on the card back."""

    code = models.CharField(max_length=10, unique=True, verbose_name='الفئة')
    name_en = models.CharField(max_length=120, verbose_name='الوصف بالإنجليزية')
    name_ar = models.CharField(max_length=120, verbose_name='الوصف بالعربية')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'code']
        verbose_name = 'فئة اعتماد'
        verbose_name_plural = 'فئات الاعتماد'

    def __str__(self):
        return f'{self.code} - {self.name_en}'


def generate_verification_token():
    return secrets.token_urlsafe(24)


class Card(models.Model):
    """Issued or draft card linked to a CardHolder."""

    STATUS_DRAFT = 'draft'
    STATUS_ACTIVE = 'active'
    STATUS_EXPIRED = 'expired'
    STATUS_SUSPENDED = 'suspended'
    STATUS_REVOKED = 'revoked'

    STATUS_CHOICES = [
        (STATUS_DRAFT, 'مسودة / Draft'),
        (STATUS_ACTIVE, 'سارية / Active'),
        (STATUS_EXPIRED, 'منتهية / Expired'),
        (STATUS_SUSPENDED, 'موقوفة / Suspended'),
        (STATUS_REVOKED, 'ملغاة / Revoked'),
    ]

    holder = models.ForeignKey(
        CardHolder,
        on_delete=models.PROTECT,
        related_name='cards',
        verbose_name='حامل البطاقة',
    )
    card_type = models.ForeignKey(
        CardType,
        on_delete=models.PROTECT,
        related_name='cards',
        verbose_name='نوع البطاقة',
    )
    accreditation_classes = models.ManyToManyField(
        AccreditationClass,
        related_name='cards',
        verbose_name='فئات الاعتماد',
    )
    serial_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        verbose_name='الرقم التسلسلي',
    )
    verification_token = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        default=generate_verification_token,
        verbose_name='رمز التحقق',
    )
    issue_date = models.DateField(verbose_name='تاريخ الإصدار')
    expiry_date = models.DateField(verbose_name='تاريخ الانتهاء')
    status = models.CharField(
        max_length=16,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
        db_index=True,
        verbose_name='الحالة',
    )
    status_reason = models.TextField(blank=True, verbose_name='سبب الحالة / ملاحظات')
    replaced_card = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replacement_cards',
        verbose_name='بدل عن البطاقة',
    )
    print_count = models.PositiveIntegerField(default=0, verbose_name='عدد مرات الطباعة')
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='issued_cards',
        verbose_name='أصدرت بواسطة',
    )
    issued_at = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ ووقت الإصدار')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'بطاقة'
        verbose_name_plural = 'البطاقات'

    def __str__(self):
        return f'{self.serial_number} - {self.holder.full_name_ar}'

    @property
    def effective_status(self):
        if self.status == self.STATUS_ACTIVE and self.expiry_date < timezone.localdate():
            return self.STATUS_EXPIRED
        return self.status

    @property
    def effective_status_label_ar(self):
        mapping = {
            self.STATUS_DRAFT: 'مسودة',
            self.STATUS_ACTIVE: 'سارية',
            self.STATUS_EXPIRED: 'منتهية الصلاحية',
            self.STATUS_SUSPENDED: 'موقوفة',
            self.STATUS_REVOKED: 'ملغاة',
        }
        return mapping.get(self.effective_status, self.effective_status)

    @property
    def effective_status_label_en(self):
        mapping = {
            self.STATUS_DRAFT: 'Draft',
            self.STATUS_ACTIVE: 'Active',
            self.STATUS_EXPIRED: 'Expired',
            self.STATUS_SUSPENDED: 'Suspended',
            self.STATUS_REVOKED: 'Revoked',
        }
        return mapping.get(self.effective_status, self.effective_status)

    @property
    def classes_summary(self):
        return ', '.join(self.accreditation_classes.values_list('code', flat=True))
