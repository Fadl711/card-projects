from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm

from .permissions import SYSTEM_PERMISSIONS

User = get_user_model()


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='اسم المستخدم',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'admin', 'autofocus': True}),
    )
    password = forms.CharField(
        label='كلمة المرور',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '••••••••'}),
    )


class SubUserCreateForm(forms.Form):
    username = forms.CharField(
        label='اسم المستخدم',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control ltr'}),
    )
    first_name = forms.CharField(
        label='الاسم الأول',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        label='الاسم الأخير',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    email = forms.EmailField(
        label='البريد الإلكتروني',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control ltr'}),
    )
    job_title = forms.CharField(
        label='المسمى الوظيفي',
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    password = forms.CharField(
        label='كلمة المرور',
        min_length=8,
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    is_active = forms.BooleanField(label='الحساب نشط', required=False, initial=True)
    permissions = forms.MultipleChoiceField(
        label='الصلاحيات الممنوحة',
        choices=SYSTEM_PERMISSIONS,
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('اسم المستخدم موجود مسبقًا.')
        return username


class SubUserUpdateForm(forms.Form):
    username = forms.CharField(
        label='اسم المستخدم',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control ltr'}),
    )
    first_name = forms.CharField(
        label='الاسم الأول',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        label='الاسم الأخير',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    email = forms.EmailField(
        label='البريد الإلكتروني',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control ltr'}),
    )
    job_title = forms.CharField(
        label='المسمى الوظيفي',
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    new_password = forms.CharField(
        label='كلمة مرور جديدة (اختياري)',
        min_length=8,
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    is_active = forms.BooleanField(label='الحساب نشط', required=False)
    permissions = forms.MultipleChoiceField(
        label='الصلاحيات الممنوحة',
        choices=SYSTEM_PERMISSIONS,
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, target_user=None, **kwargs):
        self.target_user = target_user
        super().__init__(*args, **kwargs)

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        qs = User.objects.filter(username__iexact=username)
        if self.target_user is not None:
            qs = qs.exclude(pk=self.target_user.pk)
        if qs.exists():
            raise forms.ValidationError('اسم المستخدم مستخدم بالفعل لحساب آخر.')
        return username


class AccountCredentialsForm(forms.Form):
    username = forms.CharField(
        label='اسم المستخدم',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control ltr'}),
    )
    first_name = forms.CharField(
        label='الاسم الأول',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        label='الاسم الأخير',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    email = forms.EmailField(
        label='البريد الإلكتروني',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control ltr'}),
    )
    current_password = forms.CharField(
        label='كلمة المرور الحالية (مطلوبة عند تغيير اسم المستخدم أو كلمة المرور)',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'current-password'}),
    )
    new_password = forms.CharField(
        label='كلمة المرور الجديدة (اختياري)',
        min_length=8,
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
    )
    confirm_password = forms.CharField(
        label='تأكيد كلمة المرور الجديدة',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        qs = User.objects.filter(username__iexact=username)
        if self.user is not None:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise forms.ValidationError('اسم المستخدم مستخدم بالفعل لحساب آخر.')
        return username

    def clean(self):
        cleaned = super().clean()
        new_pw = cleaned.get('new_password')
        confirm_pw = cleaned.get('confirm_password')
        current_pw = cleaned.get('current_password')
        username = cleaned.get('username')

        changing_username = bool(self.user and username and username != self.user.username)
        changing_password = bool(new_pw)

        if changing_password and new_pw != confirm_pw:
            self.add_error('confirm_password', 'كلمة المرور الجديدة وتأكيدها غير متطابقين.')

        if (changing_username or changing_password) and self.user:
            if not current_pw or not self.user.check_password(current_pw):
                self.add_error('current_password', 'يرجى إدخال كلمة المرور الحالية الصحيحة لتأكيد التغيير.')

        return cleaned

