import base64
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
import re

import arabic_reshaper
from barcode import Code128
from barcode.writer import ImageWriter
from bidi.algorithm import get_display
from django.conf import settings
from PIL import Image, ImageDraw, ImageFont, ImageOps
import qrcode
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .layout_config import (
    ACCENT_GOLD_COLOR,
    BACK_LAYOUT,
    CARD_HEIGHT_MM,
    CARD_WIDTH_MM,
    DEFAULT_TEXT_COLOR,
    FRONT_LAYOUT,
    RASTER_HEIGHT,
    RASTER_WIDTH,
)

ARABIC_RE = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]')


@dataclass
class CardRenderPayload:
    """Data container decoupled from ORM models so live previews work without saving."""

    name_en: str
    name_ar: str
    classes: list[str] = field(default_factory=list)
    blood_group: str = ''
    gender: str = ''
    dob: str = ''
    address: str = ''
    issue_date: str = ''
    expiry_date: str = ''
    serial_number: str = 'PREVIEW-0000'
    verification_url: str = 'https://example.com/verify/preview'
    photo_path: str | Path | None = None
    photo_bytes: bytes | None = None
    signature_path: str | Path | None = None
    signature_bytes: bytes | None = None
    logo_path: str | Path | None = None
    highlight_classes: bool = True


class CardRenderService:
    """Renders card front/back raster images (1011x638 @ 300 DPI) and exact CR80 2-page PDFs."""

    def __init__(self):
        self.front_template_path = Path(settings.CARD_TEMPLATES_DIR) / 'front.png'
        self.back_template_path = Path(settings.CARD_TEMPLATES_DIR) / 'back.jpeg'
        self.fonts_dir = Path(settings.FONTS_DIR)

    @staticmethod
    def contains_arabic(text: str) -> bool:
        return bool(text and ARABIC_RE.search(text))

    @classmethod
    def shape_text(cls, text: str) -> str:
        if not text:
            return ''
        if cls.contains_arabic(text):
            reshaped = arabic_reshaper.reshape(text)
            return get_display(reshaped)
        return text

    def _get_font(self, size: int, bold: bool = False, arabic: bool = False) -> ImageFont.FreeTypeFont:
        if arabic:
            candidates = ['tahomabd.ttf', 'tahoma.ttf'] if bold else ['tahoma.ttf', 'tahomabd.ttf']
        else:
            candidates = ['arialbd.ttf', 'tahomabd.ttf'] if bold else ['arial.ttf', 'tahoma.ttf']

        for filename in candidates:
            font_path = self.fonts_dir / filename
            if font_path.exists():
                return ImageFont.truetype(str(font_path), size=size)
        return ImageFont.load_default()

    def _fit_font_and_text(self, draw: ImageDraw.ImageDraw, raw_text: str, cfg: dict, force_arabic: bool = False):
        is_arabic = force_arabic or self.contains_arabic(raw_text)
        shaped = self.shape_text(raw_text)
        font_size = cfg['font_size']
        max_width = cfg.get('max_width', 450)
        bold = cfg.get('bold', False)

        font = self._get_font(font_size, bold=bold, arabic=is_arabic)
        while font_size > 11:
            bbox = draw.textbbox((0, 0), shaped, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                break
            font_size -= 1
            font = self._get_font(font_size, bold=bold, arabic=is_arabic)

        return shaped, font, is_arabic

    @staticmethod
    def _open_image_source(path_val=None, raw_bytes: bytes | None = None) -> Image.Image | None:
        try:
            if raw_bytes:
                return Image.open(BytesIO(raw_bytes))
            if path_val and Path(path_val).exists():
                return Image.open(path_val)
        except Exception:
            return None
        return None

    def _paste_holder_photo(self, canvas_img: Image.Image, payload: CardRenderPayload):
        photo = self._open_image_source(payload.photo_path, payload.photo_bytes)
        if not photo:
            return
        left, top, right, bottom = FRONT_LAYOUT['photo_box']
        box_w, box_h = right - left, bottom - top
        photo = ImageOps.exif_transpose(photo).convert('RGBA')
        fitted = ImageOps.fit(photo, (box_w, box_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))

        radius = FRONT_LAYOUT.get('photo_corner_radius', 12)
        mask = Image.new('L', (box_w, box_h), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle((0, 0, box_w, box_h), radius=radius, fill=255)
        canvas_img.paste(fitted, (left, top), mask)

    def _paste_signature(self, canvas_img: Image.Image, payload: CardRenderPayload):
        sig = self._open_image_source(payload.signature_path, payload.signature_bytes)
        if not sig:
            return
        left, top, right, bottom = FRONT_LAYOUT['signature_box']
        box_w, box_h = right - left, bottom - top
        sig = ImageOps.exif_transpose(sig).convert('RGBA')

        # Make near-white background transparent so ink sits cleanly on the ivory card surface
        datas = sig.getdata()
        cleaned = []
        for r, g, b, a in datas:
            if r > 230 and g > 230 and b > 230:
                cleaned.append((r, g, b, 0))
            else:
                cleaned.append((r, g, b, a))
        sig.putdata(cleaned)

        sig.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
        paste_x = left + (box_w - sig.width) // 2
        paste_y = top + (box_h - sig.height) // 2
        canvas_img.paste(sig, (paste_x, paste_y), sig)

    def render_front(self, payload: CardRenderPayload) -> Image.Image:
        base = Image.open(self.front_template_path).convert('RGBA')
        white_bg = Image.new('RGBA', base.size, (255, 255, 255, 255))
        base = Image.alpha_composite(white_bg, base).resize(
            (RASTER_WIDTH, RASTER_HEIGHT), Image.Resampling.LANCZOS
        )

        self._paste_holder_photo(base, payload)
        self._paste_signature(base, payload)

        draw = ImageDraw.Draw(base)
        classes_text = ', '.join(payload.classes) if payload.classes else '-'

        values = {
            'name_en': (payload.name_en or '').upper(),
            'name_ar': payload.name_ar or '',
            'classes': classes_text,
            'blood_group': payload.blood_group or '-',
            'gender': (payload.gender or '').upper(),
            'dob': payload.dob or '',
            'address': payload.address or '',
            'issue_date': payload.issue_date or '',
            'expiry_date': payload.expiry_date or '',
            'serial_number': payload.serial_number or '',
        }

        for key, cfg in FRONT_LAYOUT['fields'].items():
            text_val = values.get(key, '')
            if not text_val:
                continue

            is_ar_field = key == 'name_ar'
            shaped, font, is_arabic = self._fit_font_and_text(draw, text_val, cfg, force_arabic=is_ar_field)
            align = cfg.get('align', 'left')
            if align == 'auto':
                align = 'right' if is_arabic else 'left'

            y_pos = cfg['y']
            if align == 'right':
                x_anchor = cfg.get('right_x', cfg['x'])
                draw.text((x_anchor, y_pos), shaped, font=font, fill=DEFAULT_TEXT_COLOR, anchor='rs')
            else:
                draw.text((cfg['x'], y_pos), shaped, font=font, fill=DEFAULT_TEXT_COLOR, anchor='ls')

        return base.convert('RGB')

    def _generate_barcode_image(self, serial_number: str, target_size: tuple[int, int]) -> Image.Image:
        code_value = re.sub(r'[^A-Za-z0-9\-]', '', serial_number or 'PREVIEW-0000') or 'PREVIEW'
        writer = ImageWriter()
        barcode_obj = Code128(code_value, writer=writer)
        buf = BytesIO()
        barcode_obj.write(
            buf,
            options={
                'write_text': False,
                'module_height': 14.0,
                'module_width': 0.36,
                'quiet_zone': 2.0,
                'background': 'white',
                'foreground': '#0F2440',
            },
        )
        buf.seek(0)
        img = Image.open(buf).convert('RGB')
        # Scale proportionally to fit cleanly inside the white barcode slot
        img.thumbnail(target_size, Image.Resampling.LANCZOS)
        return img

    def _generate_qr_image(self, url: str, size_px: int) -> Image.Image:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=1,
        )
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color='#0F2440', back_color='white').convert('RGB')
        return img.resize((size_px, size_px), Image.Resampling.NEAREST)

    def render_back(self, payload: CardRenderPayload) -> Image.Image:
        base = Image.open(self.back_template_path).convert('RGB').resize(
            (RASTER_WIDTH, RASTER_HEIGHT), Image.Resampling.LANCZOS
        )
        draw = ImageDraw.Draw(base)

        # 1. Barcode inside top white container
        b_left, b_top, b_right, b_bottom = BACK_LAYOUT['barcode_box']
        b_w, b_h = b_right - b_left, b_bottom - b_top
        barcode_img = self._generate_barcode_image(payload.serial_number, (b_w, b_h))
        bx = b_left + (b_w - barcode_img.width) // 2
        by = b_top + (b_h - barcode_img.height) // 2
        base.paste(barcode_img, (bx, by))

        # 2. Serial Number above line
        ser_cfg = BACK_LAYOUT['serial_number']
        ser_font = self._get_font(ser_cfg['font_size'], bold=ser_cfg.get('bold', True), arabic=False)
        draw.text(
            (ser_cfg['x'], ser_cfg['y']),
            payload.serial_number or '',
            font=ser_font,
            fill=DEFAULT_TEXT_COLOR,
            anchor='ls',
        )

        # 3. Highlight accredited classes on the back table
        if payload.highlight_classes and payload.classes:
            markers = BACK_LAYOUT['class_markers']
            for cls_code in payload.classes:
                coords = markers.get(cls_code)
                if coords:
                    cx, cy = coords
                    draw.ellipse(
                        (cx - 5, cy - 5, cx + 5, cy + 5),
                        fill=ACCENT_GOLD_COLOR,
                        outline=DEFAULT_TEXT_COLOR,
                        width=1,
                    )

        # 4. QR Code inside verify square
        q_left, q_top, q_right, q_bottom = BACK_LAYOUT['qr_box']
        q_size = min(q_right - q_left, q_bottom - q_top)
        qr_img = self._generate_qr_image(payload.verification_url, q_size)
        qx = q_left + ((q_right - q_left) - q_size) // 2
        qy = q_top + ((q_bottom - q_top) - q_size) // 2
        base.paste(qr_img, (qx, qy))

        return base

    @staticmethod
    def image_to_base64_png(img: Image.Image) -> str:
        buf = BytesIO()
        img.save(buf, format='PNG')
        encoded = base64.b64encode(buf.getvalue()).decode('ascii')
        return f'data:image/png;base64,{encoded}'

    def render_preview_base64(self, payload: CardRenderPayload) -> dict[str, str]:
        front_img = self.render_front(payload)
        back_img = self.render_back(payload)
        return {
            'front': self.image_to_base64_png(front_img),
            'back': self.image_to_base64_png(back_img),
        }

    @classmethod
    def payload_from_card(cls, card, verification_url: str, highlight_classes: bool = True) -> CardRenderPayload:
        holder = card.holder
        return CardRenderPayload(
            name_en=holder.full_name_en,
            name_ar=holder.full_name_ar,
            classes=list(card.accreditation_classes.order_by('display_order').values_list('code', flat=True)),
            blood_group=holder.blood_group,
            gender=holder.gender_display_card,
            dob=holder.date_of_birth.strftime('%Y-%m-%d'),
            address=holder.address,
            issue_date=card.issue_date.strftime('%Y-%m-%d'),
            expiry_date=card.expiry_date.strftime('%Y-%m-%d'),
            serial_number=card.serial_number,
            verification_url=verification_url,
            photo_path=holder.photo.path if holder.photo else None,
            signature_path=holder.signature.path if holder.signature else None,
            highlight_classes=highlight_classes,
        )

    def generate_pdf(self, payload: CardRenderPayload) -> bytes:
        """
        Generate a print-ready 2-page PDF at exact CR80 dimensions (85.6mm x 53.98mm),
        zero margins, 300 DPI raster assets (1011 x 638).
        Page 1: Front | Page 2: Back
        """
        front_img = self.render_front(payload)
        back_img = self.render_back(payload)

        front_buf = BytesIO()
        back_buf = BytesIO()
        front_img.save(front_buf, format='PNG', dpi=(300, 300))
        back_img.save(back_buf, format='PNG', dpi=(300, 300))
        front_buf.seek(0)
        back_buf.seek(0)

        page_w = CARD_WIDTH_MM * mm
        page_h = CARD_HEIGHT_MM * mm

        pdf_buf = BytesIO()
        c = canvas.Canvas(pdf_buf, pagesize=(page_w, page_h))
        c.setTitle(f'Card {payload.serial_number}')

        # Page 1: Front
        c.drawImage(ImageReader(front_buf), 0, 0, width=page_w, height=page_h)
        c.showPage()

        # Page 2: Back
        c.drawImage(ImageReader(back_buf), 0, 0, width=page_w, height=page_h)
        c.showPage()

        c.save()
        pdf_buf.seek(0)
        return pdf_buf.getvalue()

