from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Immutable audit trail for all sensitive system operations."""

    ACTION_CHOICES = [
        ('holder_created', 'إضافة حامل بطاقة'),
        ('holder_updated', 'تعديل بيانات حامل بطاقة'),
        ('holder_archived', 'أرشفة حامل بطاقة'),
        ('holder_restored', 'استعادة حامل بطاقة'),
        ('card_created', 'إنشاء مسودة بطاقة'),
        ('card_issued', 'إصدار بطاقة'),
        ('card_updated', 'تعديل بطاقة'),
        ('card_renewed', 'تجديد بطاقة'),
        ('card_suspended', 'إيقاف بطاقة'),
        ('card_revoked', 'إلغاء بطاقة'),
        ('card_replaced', 'إصدار بدل فاقد'),
        ('card_reprinted', 'إعادة طباعة / تنزيل PDF'),
        ('user_created', 'إنشاء مستخدم'),
        ('user_updated', 'تعديل مستخدم'),
        ('permissions_changed', 'تغيير الصلاحيات'),
        ('settings_updated', 'تحديث إعدادات النظام'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        verbose_name='المستخدم',
    )
    action = models.CharField(max_length=40, choices=ACTION_CHOICES, verbose_name='نوع العملية')
    target_model = models.CharField(max_length=60, blank=True, verbose_name='السجل المتأثر')
    target_id = models.CharField(max_length=64, blank=True, verbose_name='معرف السجل')
    target_label = models.CharField(max_length=255, blank=True, verbose_name='وصف السجل')
    details = models.JSONField(default=dict, blank=True, verbose_name='التفاصيل')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='عنوان IP')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='التاريخ والوقت')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'سجل عملية'
        verbose_name_plural = 'سجل العمليات'

    def __str__(self):
        return f'{self.get_action_display()} - {self.target_label or self.target_id}'

    def delete(self, *args, **kwargs):
        raise PermissionError('Audit logs cannot be deleted.')
