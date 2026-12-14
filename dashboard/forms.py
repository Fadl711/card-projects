from django import forms
from .models import SystemSettings


class SystemSettingsForm(forms.ModelForm):
    class Meta:
        model = SystemSettings
        fields = [
            'organization_name_ar',
            'organization_name',
            'logo',
            'contact_email',
            'contact_phone',
            'contact_address',
            'default_language',
            'default_validity_days',
            'serial_prefix',
            'print_dpi',
            'highlight_back_classes',
        ]
        widgets = {
            'organization_name_ar': forms.TextInput(attrs={'class': 'form-control'}),
            'organization_name': forms.TextInput(attrs={'class': 'form-control ltr'}),
            'logo': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control ltr'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control mono'}),
            'contact_address': forms.TextInput(attrs={'class': 'form-control'}),
            'default_language': forms.Select(attrs={'class': 'form-select'}),
            'default_validity_days': forms.NumberInput(attrs={'class': 'form-control mono', 'min': 1, 'max': 3650}),
            'serial_prefix': forms.TextInput(attrs={'class': 'form-control mono', 'maxlength': 10}),
            'print_dpi': forms.NumberInput(attrs={'class': 'form-control mono', 'min': 150, 'max': 600}),
        }

