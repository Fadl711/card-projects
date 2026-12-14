from django.conf import settings
from django.db import models


class UserAccessProfile(models.Model):
    """Holds custom granular RBAC permissions and display metadata for system operators."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='access_profile',
    )
    job_title = models.CharField(max_length=120, blank=True, verbose_name='المسمى الوظيفي')
    phone = models.CharField(max_length=40, blank=True, verbose_name='رقم التواصل')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'ملف صلاحيات المستخدم'
        verbose_name_plural = 'ملفات صلاحيات المستخدمين'
        default_permissions = ()
        permissions = [
            ('view_holders', 'عرض حاملي البطاقات'),
            ('add_holders', 'إضافة حاملي البطاقات'),
            ('edit_holders', 'تعديل حاملي البطاقات'),
            ('issue_cards', 'إصدار البطاقات'),
            ('edit_cards', 'تعديل البطاقات'),
            ('renew_cards', 'تجديد البطاقات'),
            ('suspend_cards', 'إيقاف البطاقات'),
            ('revoke_cards', 'إلغاء البطاقات'),
            ('print_cards', 'طباعة البطاقات وتصدير PDF'),
            ('view_reports', 'عرض التقارير وسجل العمليات'),
            ('manage_accounts', 'إدارة الحسابات والصلاحيات'),
        ]

    def __str__(self):
        return self.user.get_full_name() or self.user.username
