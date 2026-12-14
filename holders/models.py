from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


def validate_image_file(file_obj):
    if not file_obj:
        return
    max_bytes = 5 * 1024 * 1024
    if getattr(file_obj, 'size', 0) > max_bytes:
        raise ValidationError('حجم الصورة يجب ألا يتجاوز 5 ميجابايت.')
    name = (getattr(file_obj, 'name', '') or '').lower()
    if name and not name.endswith(('.jpg', '.jpeg', '.png', '.webp')):
        raise ValidationError('صيغة الملف غير مدعومة. الصيغ المسموحة: JPG, PNG, WEBP.')


class CardHolder(models.Model):
    """Person eligible for card issuance."""

    GENDER_CHOICES = [
        ('M', 'ذكر / Male'),
        ('F', 'أنثى / Female'),
    ]

    BLOOD_GROUP_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    ]

    full_name_ar = models.CharField(max_length=160, verbose_name='الاسم بالعربية')
    full_name_en = models.CharField(max_length=160, verbose_name='الاسم بالإنجليزية')
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name='الجنس')
    date_of_birth = models.DateField(verbose_name='تاريخ الميلاد')
    blood_group = models.CharField(max_length=4, choices=BLOOD_GROUP_CHOICES, verbose_name='فصيلة الدم')
    nationality = models.CharField(max_length=80, verbose_name='الجنسية')
    address = models.CharField(max_length=255, verbose_name='العنوان')
    national_id = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        verbose_name='رقم الهوية / المرجع',
    )
    photo = models.ImageField(
        upload_to='holders/photos/',
        validators=[validate_image_file],
        blank=True,
        null=True,
        verbose_name='الصورة الشخصية',
    )
    signature = models.ImageField(
        upload_to='holders/signatures/',
        validators=[validate_image_file],
        blank=True,
        null=True,
        verbose_name='التوقيع',
    )
    is_archived = models.BooleanField(default=False, db_index=True, verbose_name='مؤرشف')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_holders',
        verbose_name='أنشئ بواسطة',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'حامل بطاقة'
        verbose_name_plural = 'حاملو البطاقات'

    def __str__(self):
        return f'{self.full_name_ar} ({self.national_id})'

    @property
    def gender_display_card(self):
        return 'MALE' if self.gender == 'M' else 'FEMALE'
