from datetime import date, timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from pypdf import PdfReader

from audit.models import AuditLog
from cards.models import AccreditationClass, Card, CardType
from cards.services import CardService
from dashboard.models import SystemSettings
from holders.models import CardHolder
from printing.layout_config import RASTER_HEIGHT, RASTER_WIDTH
from printing.services import CardRenderPayload, CardRenderService
from verification.models import VerificationLog

User = get_user_model()


def make_test_image_file(name='photo.png', color=(25, 55, 95), size=(300, 360)):
    buf = BytesIO()
    Image.new('RGB', size, color=color).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


class CardManagementSystemTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        SystemSettings.get_solo()
        cls.card_type = CardType.objects.create(
            code='IDP',
            name_ar='رخصة قيادة دولية',
            name_en='International Driver Permit',
            default_validity_days=365,
        )
        cls.cls_b = AccreditationClass.objects.create(
            code='B',
            name_en='Passenger cars',
            name_ar='مركبات ركاب',
            display_order=1,
        )
        cls.cls_c = AccreditationClass.objects.create(
            code='C',
            name_en='Heavy goods vehicles',
            name_ar='مركبات نقل ثقيل',
            display_order=2,
        )

    def setUp(self):
        self.admin = User.objects.create_superuser('admin_test', 'admin@test.local', 'StrongPass123!')
        self.operator = User.objects.create_user('op_test', 'op@test.local', 'StrongPass123!')
        self.holder = CardHolder.objects.create(
            full_name_ar='طارق عبد الرحمن القحطاني',
            full_name_en='Tariq Al-Qahtani',
            gender='M',
            date_of_birth=date(1992, 5, 14),
            blood_group='O+',
            nationality='سعودي',
            address='الرياض - حي العليا',
            national_id='1098765432',
            photo=make_test_image_file('holder.png'),
            signature=make_test_image_file('sig.png', color=(20, 20, 20), size=(240, 80)),
            created_by=self.admin,
        )

    def test_permissions_enforce_403_for_unauthorized_operator(self):
        self.client.force_login(self.operator)
        resp = self.client.get(reverse('holders:list'))
        self.assertEqual(resp.status_code, 403)

        perm = Permission.objects.get(content_type__app_label='accounts', codename='view_holders')
        self.operator.user_permissions.add(perm)
        resp_ok = self.client.get(reverse('holders:list'))
        self.assertEqual(resp_ok.status_code, 200)

    def test_holder_duplicate_national_id_rejected(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse('holders:create'),
            {
                'full_name_ar': 'شخص مكرر',
                'full_name_en': 'Duplicate Person',
                'gender': 'M',
                'date_of_birth': '1990-01-01',
                'blood_group': 'A+',
                'nationality': 'سعودي',
                'address': 'جدة',
                'national_id': '1098765432',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'مسجل مسبقًا')

    def test_card_lifecycle_serial_uniqueness_and_audit(self):
        today = timezone.localdate()
        classes_qs = AccreditationClass.objects.filter(code__in=['B', 'C'])

        c1 = CardService.issue_card(
            holder=self.holder,
            card_type=self.card_type,
            classes_qs=classes_qs,
            issue_date=today,
            expiry_date=today + timedelta(days=365),
            user=self.admin,
        )
        c2 = CardService.issue_card(
            holder=self.holder,
            card_type=self.card_type,
            classes_qs=classes_qs,
            issue_date=today,
            expiry_date=today + timedelta(days=365),
            user=self.admin,
        )
        self.assertNotEqual(c1.serial_number, c2.serial_number)
        self.assertNotEqual(c1.verification_token, c2.verification_token)
        self.assertEqual(c1.status, Card.STATUS_ACTIVE)

        # Renew
        new_exp = today + timedelta(days=730)
        CardService.renew_card(c1, new_exp, user=self.admin)
        c1.refresh_from_db()
        self.assertEqual(c1.expiry_date, new_exp)

        # Suspend & Reactivate
        CardService.suspend_card(c1, 'تدقيق', user=self.admin)
        c1.refresh_from_db()
        self.assertEqual(c1.status, Card.STATUS_SUSPENDED)

        CardService.reactivate_card(c1, user=self.admin)
        c1.refresh_from_db()
        self.assertEqual(c1.status, Card.STATUS_ACTIVE)

        # Replace (revokes old & creates new)
        replacement = CardService.replace_card(c1, 'فقدان', user=self.admin)
        c1.refresh_from_db()
        self.assertEqual(c1.status, Card.STATUS_REVOKED)
        self.assertEqual(replacement.status, Card.STATUS_ACTIVE)
        self.assertEqual(replacement.replaced_card, c1)

        # Automatic expiry detection
        expired_card = CardService.issue_card(
            holder=self.holder,
            card_type=self.card_type,
            classes_qs=classes_qs,
            issue_date=today - timedelta(days=400),
            expiry_date=today - timedelta(days=10),
            user=self.admin,
        )
        self.assertEqual(expired_card.effective_status, Card.STATUS_EXPIRED)

        # AuditLog immutability
        log = AuditLog.objects.first()
        self.assertIsNotNone(log)
        with self.assertRaises(PermissionError):
            log.delete()

    def test_public_qr_verification_and_logs(self):
        today = timezone.localdate()
        card = CardService.issue_card(
            holder=self.holder,
            card_type=self.card_type,
            classes_qs=AccreditationClass.objects.filter(code='B'),
            issue_date=today,
            expiry_date=today + timedelta(days=100),
            user=self.admin,
        )

        # Public page requires no login
        resp = self.client.get(reverse('verification:verify_public', kwargs={'token': card.verification_token}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, card.serial_number)
        self.assertContains(resp, 'ACTIVE')

        # Revoked status reflected live
        CardService.revoke_card(card, 'إلغاء اختباري', user=self.admin)
        resp_rev = self.client.get(reverse('verification:verify_public', kwargs={'token': card.verification_token}))
        self.assertContains(resp_rev, 'REVOKED')

        # Invalid token
        resp_inv = self.client.get(reverse('verification:verify_public', kwargs={'token': 'NONEXISTENT-TOKEN-123'}))
        self.assertEqual(resp_inv.status_code, 200)
        self.assertContains(resp_inv, 'INVALID')

        self.assertEqual(VerificationLog.objects.count(), 3)

    def test_card_render_service_raster_and_exact_pdf_dimensions(self):
        today = timezone.localdate()
        card = CardService.issue_card(
            holder=self.holder,
            card_type=self.card_type,
            classes_qs=AccreditationClass.objects.filter(code__in=['B', 'C']),
            issue_date=today,
            expiry_date=today + timedelta(days=365),
            user=self.admin,
        )
        renderer = CardRenderService()
        payload = renderer.payload_from_card(
            card,
            verification_url=f'https://example.com/verify/{card.verification_token}/',
        )
        front_img = renderer.render_front(payload)
        back_img = renderer.render_back(payload)

        self.assertEqual(front_img.size, (RASTER_WIDTH, RASTER_HEIGHT))
        self.assertEqual(back_img.size, (RASTER_WIDTH, RASTER_HEIGHT))

        # Test HTTP PDF download endpoint & verify exact 2-page 85.6mm x 53.98mm dimensions
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('printing:download_pdf', kwargs={'pk': card.pk}))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'application/pdf')

        reader = PdfReader(BytesIO(resp.content))
        self.assertEqual(len(reader.pages), 2)

        expected_w_pt = 85.6 * 72.0 / 25.4   # ~242.6457 pt
        expected_h_pt = 53.98 * 72.0 / 25.4  # ~153.0142 pt
        for page in reader.pages:
            box = page.mediabox
            self.assertAlmostEqual(float(box.width), expected_w_pt, delta=0.5)
            self.assertAlmostEqual(float(box.height), expected_h_pt, delta=0.5)

    def test_self_service_username_and_password_change(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse('accounts:profile'),
            {
                'username': 'chief_admin',
                'first_name': 'System',
                'last_name': 'Admin',
                'email': 'chief@test.local',
                'current_password': 'StrongPass123!',
                'new_password': 'NewStrongPass456!',
                'confirm_password': 'NewStrongPass456!',
            },
        )
        self.assertRedirects(resp, reverse('accounts:profile'))
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.username, 'chief_admin')
        self.assertTrue(self.admin.check_password('NewStrongPass456!'))

