from django.db import models


class SystemSettings(models.Model):
    """Singleton settings stored in database for branding, issuance defaults, and printing."""

    LANGUAGE_CHOICES = [
        ('ar', 'العربية (RTL)'),
        ('en', 'English (LTR)'),
    ]

    organization_name = models.CharField(
        max_length=150,
        default='Roadwise International Club',
        verbose_name='اسم الجهة (بالإنجليزية)',
    )
    organization_name_ar = models.CharField(
        max_length=150,
        default='نادي رودوايز الدولي',
        verbose_name='اسم الجهة (بالعربية)',
    )
    logo = models.ImageField(
        upload_to='system/logo/',
        blank=True,
        null=True,
        verbose_name='شعار الجهة',
    )
    contact_email = models.EmailField(blank=True, verbose_name='البريد الإلكتروني')
    contact_phone = models.CharField(max_length=50, blank=True, verbose_name='رقم الهاتف')
    contact_address = models.CharField(max_length=255, blank=True, verbose_name='العنوان')
    default_language = models.CharField(
        max_length=5,
        choices=LANGUAGE_CHOICES,
        default='ar',
        verbose_name='اللغة الافتراضية',
    )
    default_validity_days = models.PositiveIntegerField(
        default=365,
        verbose_name='مدة صلاحية البطاقة الافتراضية (بالأيام)',
    )
    serial_prefix = models.CharField(
        max_length=10,
        default='RW',
        verbose_name='بادئة الرقم التسلسلي',
    )
    print_dpi = models.PositiveIntegerField(
        default=300,
        verbose_name='دقة الطباعة (DPI)',
    )
    highlight_back_classes = models.BooleanField(
        default=True,
        verbose_name='تمييز فئات الاعتماد في الوجه الخلفي للبطاقة',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'إعدادات النظام'
        verbose_name_plural = 'إعدادات النظام'

    def __str__(self):
        return self.organization_name_ar or self.organization_name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
