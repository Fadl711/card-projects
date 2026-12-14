from datetime import timedelta
from django import forms
from django.utils import timezone

from holders.models import CardHolder
from .models import AccreditationClass, Card, CardType


class CardWizardForm(forms.Form):
    holder = forms.ModelChoiceField(
        label='حامل البطاقة',
        queryset=CardHolder.objects.filter(is_archived=False).order_by('-created_at'),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    card_type = forms.ModelChoiceField(
        label='نوع البطاقة',
        queryset=CardType.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    accreditation_classes = forms.ModelMultipleChoiceField(
        label='فئات الاعتماد',
        queryset=AccreditationClass.objects.order_by('display_order'),
        widget=forms.CheckboxSelectMultiple,
        required=True,
    )
    issue_date = forms.DateField(
        label='تاريخ الإصدار',
        widget=forms.DateInput(attrs={'class': 'form-control mono', 'type': 'date'}),
    )
    expiry_date = forms.DateField(
        label='تاريخ الانتهاء',
        widget=forms.DateInput(attrs={'class': 'form-control mono', 'type': 'date'}),
    )
    notes = forms.CharField(
        label='ملاحظات الإصدار (اختياري)',
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
    )

    def clean(self):
        cleaned = super().clean()
        issue_date = cleaned.get('issue_date')
        expiry_date = cleaned.get('expiry_date')
        if issue_date and expiry_date and expiry_date <= issue_date:
            raise forms.ValidationError('يجب أن يكون تاريخ الانتهاء بعد تاريخ الإصدار.')
        return cleaned


class CardEditForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ['card_type', 'accreditation_classes', 'issue_date', 'expiry_date', 'status_reason']
        widgets = {
            'card_type': forms.Select(attrs={'class': 'form-select'}),
            'accreditation_classes': forms.CheckboxSelectMultiple(),
            'issue_date': forms.DateInput(attrs={'class': 'form-control mono', 'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'class': 'form-control mono', 'type': 'date'}),
            'status_reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def clean(self):
        cleaned = super().clean()
        issue_date = cleaned.get('issue_date')
        expiry_date = cleaned.get('expiry_date')
        if issue_date and expiry_date and expiry_date <= issue_date:
            raise forms.ValidationError('يجب أن يكون تاريخ الانتهاء بعد تاريخ الإصدار.')
        return cleaned


class CardRenewForm(forms.Form):
    new_expiry_date = forms.DateField(
        label='تاريخ الانتهاء الجديد',
        initial=lambda: timezone.localdate() + timedelta(days=365),
        widget=forms.DateInput(attrs={'class': 'form-control mono', 'type': 'date'}),
    )
    reason = forms.CharField(
        label='ملاحظة التجديد',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )

