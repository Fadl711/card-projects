# نظام إدارة وإصدار البطاقات والتحقق الإلكتروني
**Card Management & Electronic Verification System — Django Modular Monolith (V1)**

نظام ويب متكامل لإدارة حاملي البطاقات، إصدار البطاقات المعتمدة وفق التصميمين المرجعيين (`Card/1.png` و `Card/2.jpeg`)، طباعة ملفات **PDF** حقيقية بالأبعاد القياسية (`85.6mm × 53.98mm` عند `300 DPI`)، والتحقق الإلكتروني العام عبر **QR Code**.

---

## المعمارية والتطبيقات
- `accounts`: المصادقة، الحسابات الفرعية، وتعديل اسم المستخدم وكلمة المرور، و 11 صلاحية دقيقة (`accounts/permissions.py`).
- `holders`: إدارة حاملي البطاقات، قص وضبط الصورة الشخصية، الأرشفة ومنع تكرار رقم الهوية.
- `cards`: إدارة البطاقات، حالات الدورة الكاملة (`Draft`, `Active`, `Expired`, `Suspended`, `Revoked`)، معالج الإصدار من 8 خطوات مع معاينة فورية، وإصدار بدل الفاقد.
- `printing`: محرك `CardRenderService` وملف الإحداثيات المركزي `printing/layout_config.py` وتصدير PDF بصفحتين.
- `verification`: التحقق الإلكتروني العام `/verify/<token>/` المتجاوب للهواتف وسجل `VerificationLog`.
- `dashboard`: لوحة التحكم بإحصائيات حقيقية من قاعدة البيانات، إعدادات النظام `SystemSettings`، والنسخ الاحتياطي.
- `audit`: سجل عمليات غير قابل للتعديل أو الحذف (`AuditLog`).

---

## طريقة التثبيت والتجهيز لأول مرة (First-Time Setup Guide)

### المتطلبات الأساسية
- **Python 3.12** (أو 3.11+)
- **Git**

### الخطوة 1: استنساخ المشروع من GitHub
```bash
git clone https://github.com/Fadl711/card-projects.git
cd card-projects
```

### الخطوة 2: إنشاء وتفعيل البيئة الافتراضية وتثبيت المكتبات
**على Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**على Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### الخطوة 3: إعداد ملف متغيرات البيئة (`.env`)
انسخ ملف المثال `.env.example` إلى `.env`:

**على Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**على Linux / macOS:**
```bash
cp .env.example .env
```
> للتشغيل المحلي تأكد من وجود `DJANGO_DEBUG=True` داخل `.env`، وعند النشر الإنتاجي ضع `DJANGO_DEBUG=False` مع `SECRET_KEY` قوي ورابط `SITE_URL` الفعلي لروابط الـ QR.

### الخطوة 4: تهيئة قاعدة البيانات والبيانات المرجعية
```bash
python manage.py migrate
python manage.py seed_defaults
python manage.py collectstatic --noinput
```
يقوم أمر `seed_defaults` ببذر إعدادات النظام الأساسية ونوع البطاقة الافتراضي وفئات الاعتماد الـ 13 فقط (بدون أي بيانات وهمية).

### الخطوة 5: إنشاء حساب المدير الأول
**الطريقة القياسية (موصى بها للإنتاج):**
```bash
python manage.py createsuperuser
```
*(أو إذا كنت تريد إنشاء حساب مدير افتراضي سريع محليًا باسم `admin` وكلمة مرور `admin` عبر سطر الأوامر، يمكنك تغييره لاحقًا من داخل النظام عبر قائمة الحساب الشخصي `/accounts/profile/`)*:
```bash
python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'card_management_system.settings'); django.setup(); from django.contrib.auth import get_user_model; U=get_user_model(); u,_=U.objects.get_or_create(username='admin', defaults={'is_staff':True,'is_superuser':True}); u.is_staff=True; u.is_superuser=True; u.set_password('admin'); u.save()"
```

### الخطوة 6: تشغيل الخادم المحلي
```bash
python manage.py runserver
```
ثم افتح المتصفح على: `http://127.0.0.1:8000`

---

## تخصيص الواجهات والتصميم المركزي
- **الواجهات والهوية البصرية:** جميع الألوان، الخطوط، التباعد، الحواف، والمكونات القياسية موجودة في ملف مركزي واحد:
  - [`static/css/design-system.css`](static/css/design-system.css)
- **مواضع بيانات البطاقة:** جميع إحداثيات الوجهين الأمامي والخلفي وأبعاد الطباعة موجودة في ملف مركزي واحد:
  - [`printing/layout_config.py`](printing/layout_config.py)
- **الخطوط المضمنة:** محفوظة داخل `assets/fonts/` لضمان التشكيل والطباعة العربية الصحيحة على أي بيئة استضافة دون الاعتماد على خطوط نظام التشغيل.

---

## النشر على الاستضافات المجانية (Render / Free Tier)

المشروع مجهز للعمل على الاستضافات المجانية عبر:
- `requirements.txt`
- `Procfile`
- `runtime.txt`
- `render.yaml`
- `build.sh`
- `WhiteNoise` للملفات الثابتة و `dj-database-url` مع تفعيل `DEBUG=False` افتراضيًا عند غياب `.env` المحلي.

### تنبيه مهم حول تخزين الملفات في الاستضافات المجانية
> **قيود التخزين المؤقت (Ephemeral Filesystem):**
> معظم منصات الاستضافة المجانية (مثل Render Free Tier) تمسح نظام الملفات المحلي عند إعادة تشغيل الحاوية أو إعادة النشر.
> - لقاعدة البيانات: استخدم قاعدة PostgreSQL خارجية عبر متغير `DATABASE_URL` في الإنتاج بدلاً من SQLite.
> - لصور حاملي البطاقات والتوقيعات والشعارات (`MEDIA_ROOT`): يلزم ربط خدمة تخزين كائنات دائمة خارجية (مثل **Cloudflare R2** أو **AWS S3** أو **Cloudinary** عبر `django-storages`) عند النشر الفعلي على استضافة لا توفر قرصًا دائمًا.

---

## تشغيل الاختبارات
```bash
python manage.py test tests -v 2
```
