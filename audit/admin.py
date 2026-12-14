from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'action', 'target_model', 'target_label', 'ip_address')
    list_filter = ('action', 'created_at')
    search_fields = ('target_label', 'target_id', 'user__username')
    readonly_fields = ('user', 'action', 'target_model', 'target_id', 'target_label', 'details', 'ip_address', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
