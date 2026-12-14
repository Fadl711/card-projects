from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Permission
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from audit.services import AuditService
from .forms import AccountCredentialsForm, LoginForm, SubUserCreateForm, SubUserUpdateForm
from .models import UserAccessProfile
from .permissions import PERM_CODES, require_perm

User = get_user_model()


class SystemLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True


class SystemLogoutView(LogoutView):
    next_page = 'accounts:login'


@require_perm('manage_accounts')
def user_list(request):
    users = User.objects.select_related('access_profile').prefetch_related('user_permissions').order_by('-date_joined')
    return render(request, 'accounts/user_list.html', {'users': users})


@require_perm('manage_accounts')
@transaction.atomic
def user_create(request):
    if request.method == 'POST':
        form = SubUserCreateForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            user = User.objects.create_user(
                username=cd['username'],
                email=cd['email'],
                password=cd['password'],
                first_name=cd['first_name'],
                last_name=cd['last_name'],
                is_active=cd['is_active'],
            )
            UserAccessProfile.objects.create(user=user, job_title=cd.get('job_title', ''))
            perms = Permission.objects.filter(
                content_type__app_label='accounts',
                codename__in=cd.get('permissions', []),
            )
            user.user_permissions.set(perms)

            AuditService.log(
                user=request.user,
                action='user_created',
                target=user,
                target_label=user.username,
                details={'permissions': cd.get('permissions', [])},
                request=request,
            )
            messages.success(request, f'تم إنشاء حساب "{user.username}" بنجاح.')
            return redirect('accounts:user_list')
    else:
        form = SubUserCreateForm()

    return render(request, 'accounts/user_form.html', {'form': form, 'is_edit': False})


@require_perm('manage_accounts')
@transaction.atomic
def user_edit(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    profile, _ = UserAccessProfile.objects.get_or_create(user=target_user)
    current_perms = list(
        target_user.user_permissions.filter(
            content_type__app_label='accounts',
            codename__in=PERM_CODES,
        ).values_list('codename', flat=True)
    )

    if request.method == 'POST':
        form = SubUserUpdateForm(request.POST, target_user=target_user)
        if form.is_valid():
            cd = form.cleaned_data
            target_user.username = cd['username']
            target_user.first_name = cd['first_name']
            target_user.last_name = cd['last_name']
            target_user.email = cd['email']
            if not target_user.is_superuser:
                target_user.is_active = cd['is_active']
            password_changed = bool(cd.get('new_password'))
            if password_changed:
                target_user.set_password(cd['new_password'])
            target_user.save()

            if password_changed and target_user == request.user:
                update_session_auth_hash(request, target_user)

            profile.job_title = cd.get('job_title', '')
            profile.save()

            new_perm_codes = cd.get('permissions', [])
            if not target_user.is_superuser:
                perms = Permission.objects.filter(
                    content_type__app_label='accounts',
                    codename__in=new_perm_codes,
                )
                target_user.user_permissions.set(perms)

            AuditService.log(
                user=request.user,
                action='permissions_changed' if set(current_perms) != set(new_perm_codes) else 'user_updated',
                target=target_user,
                target_label=target_user.username,
                details={'old_permissions': current_perms, 'new_permissions': new_perm_codes},
                request=request,
            )
            messages.success(request, f'تم تحديث بيانات وصلاحيات "{target_user.username}" بنجاح.')
            return redirect('accounts:user_list')
    else:
        form = SubUserUpdateForm(
            target_user=target_user,
            initial={
                'username': target_user.username,
                'first_name': target_user.first_name,
                'last_name': target_user.last_name,
                'email': target_user.email,
                'job_title': profile.job_title,
                'is_active': target_user.is_active,
                'permissions': current_perms,
            },
        )

    return render(
        request,
        'accounts/user_form.html',
        {'form': form, 'is_edit': True, 'target_user': target_user},
    )


@login_required
@transaction.atomic
def my_account(request):
    """Allow the signed-in user (including admin) to change username, profile, or password."""
    user = request.user
    if request.method == 'POST':
        form = AccountCredentialsForm(request.POST, user=user)
        if form.is_valid():
            cd = form.cleaned_data
            old_username = user.username
            user.username = cd['username']
            user.first_name = cd['first_name']
            user.last_name = cd['last_name']
            user.email = cd['email']
            password_changed = bool(cd.get('new_password'))
            if password_changed:
                user.set_password(cd['new_password'])
            user.save()

            if password_changed:
                update_session_auth_hash(request, user)

            AuditService.log(
                user=user,
                action='user_updated',
                target=user,
                target_label=user.username,
                details={
                    'self_service': True,
                    'username_changed': old_username != user.username,
                    'password_changed': password_changed,
                },
                request=request,
            )
            messages.success(request, 'تم تحديث بيانات الحساب والدخول بنجاح.')
            return redirect('accounts:profile')
    else:
        form = AccountCredentialsForm(
            user=user,
            initial={
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
            },
        )

    return render(request, 'accounts/profile.html', {'form': form})
