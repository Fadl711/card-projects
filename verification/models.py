from django.db import models
from cards.models import Card


class VerificationLog(models.Model):
    """Audit log of every public or internal QR/token verification attempt."""

    RESULT_CHOICES = [
        ('active', 'سارية / Active'),
        ('expired', 'منتهية / Expired'),
        ('suspended', 'موقوفة / Suspended'),
        ('revoked', 'ملغاة / Revoked'),
        ('invalid', 'غير صالحة / Invalid'),
    ]

    card = models.ForeignKey(
        Card,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verification_logs',
        verbose_name='البطاقة',
    )
    token_checked = models.CharField(max_length=100, db_index=True, verbose_name='الرمز المفحوص')
    result_status = models.CharField(max_length=16, choices=RESULT_CHOICES, verbose_name='نتيجة التحقق')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='عنوان IP')
    user_agent = models.CharField(max_length=512, blank=True, verbose_name='المتصفح / الجهاز')
    checked_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='وقت التحقق')

    class Meta:
        ordering = ['-checked_at']
        verbose_name = 'سجل تحقق'
        verbose_name_plural = 'سجلات التحقق'

    def __str__(self):
        return f'{self.token_checked} -> {self.result_status}'
