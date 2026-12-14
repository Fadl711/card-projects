import base64
import uuid
from django import forms
from django.core.files.base import ContentFile
from .models import CardHolder


class CardHolderForm(forms.ModelForm):
    cropped_photo_data = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = CardHolder
        fields = [
            'full_name_ar',
            'full_name_en',
            'gender',
            'date_of_birth',
            'blood_group',
            'nationality',
            'address',
            'national_id',
            'photo',
            'signature',
        ]
        widgets = {
            'full_name_ar': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'مثال: طارق عبد الرحمن القحطاني'}),
            'full_name_en': forms.TextInput(attrs={'class': 'form-control ltr', 'placeholder': 'e.g. Tariq Al-Qahtani'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control mono', 'type': 'date'}),
            'blood_group': forms.Select(attrs={'class': 'form-select ltr'}),
            'nationality': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'سعودي / Saudi'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'الرياض - حي العليا'}),
            'national_id': forms.TextInput(attrs={'class': 'form-control mono', 'placeholder': '10XXXXXXXX'}),
            'photo': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/jpeg,image/png,image/webp'}),
            'signature': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/jpeg,image/png,image/webp'}),
        }

    def clean_national_id(self):
        nid = (self.cleaned_data.get('national_id') or '').strip()
        qs = CardHolder.objects.filter(national_id__iexact=nid)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('رقم الهوية / المرجع مسجل مسبقًا لشخص آخر.')
        return nid

    def save(self, commit=True):
        instance = super().save(commit=False)
        cropped_b64 = (self.cleaned_data.get('cropped_photo_data') or '').strip()
        if cropped_b64 and cropped_b64.startswith('data:image/'):
            header, encoded = cropped_b64.split(';base64,', 1)
            ext = header.split('/')[-1].lower()
            if ext not in ('png', 'jpeg', 'jpg', 'webp'):
                ext = 'png'
            file_name = f'holder_{uuid.uuid4().hex[:12]}.{ext}'
            instance.photo = ContentFile(base64.b64decode(encoded), name=file_name)
        if commit:
            instance.save()
        return instance

