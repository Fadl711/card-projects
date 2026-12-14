from django.core.management.base import BaseCommand
from cards.models import AccreditationClass, CardType
from dashboard.models import SystemSettings


DEFAULT_CLASSES = [
    ('A', 'Motorcycles', 'دراجات نارية', 1),
    ('A1', 'Light motorcycles', 'دراجات نارية خفيفة', 2),
    ('B', 'Passenger cars', 'مركبات ركاب', 3),
    ('B1', 'Quadricycles', 'مركبات رباعية', 4),
    ('C', 'Heavy goods vehicles', 'مركبات نقل ثقيل', 5),
    ('C1', 'Medium goods vehicles', 'مركبات نقل متوسط', 6),
    ('D', 'Buses', 'حافلات', 7),
    ('D1', 'Minibuses', 'حافلات صغيرة', 8),
    ('BE', 'Car and trailer', 'مركبة ومقطورة', 9),
    ('C1E', 'Medium goods vehicle and trailer', 'نقل متوسط ومقطورة', 10),
    ('CE', 'Heavy goods vehicle and trailer', 'نقل ثقيل ومقطورة', 11),
    ('D1E', 'Minibus and trailer', 'حافلة صغيرة ومقطورة', 12),
    ('DE', 'Bus and trailer', 'حافلة ومقطورة', 13),
]


class Command(BaseCommand):
    help = 'Seed essential system settings, default card type, and accreditation classes (no dummy data).'

    def handle(self, *args, **options):
        SystemSettings.get_solo()

        CardType.objects.get_or_create(
            code='IDP',
            defaults={
                'name_ar': 'رخصة قيادة دولية',
                'name_en': 'International Driver Permit',
                'default_validity_days': 365,
                'is_active': True,
            },
        )

        for code, name_en, name_ar, order in DEFAULT_CLASSES:
            AccreditationClass.objects.update_or_create(
                code=code,
                defaults={
                    'name_en': name_en,
                    'name_ar': name_ar,
                    'display_order': order,
                },
            )

        self.stdout.write(self.style.SUCCESS('Default reference data seeded successfully.'))

