"""Read-only admin: the journals are append-only (RG01)."""
from django.contrib import admin

from omni.core.models import AuditLog

from .models import LoginEvent


class ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditLog)
class AuditLogAdmin(ReadOnly):
    list_display = ("at", "actor", "entity", "action", "object_type", "object_id")
    list_filter = ("action", "entity")
    search_fields = ("action", "object_type", "object_id")


@admin.register(LoginEvent)
class LoginEventAdmin(ReadOnly):
    list_display = ("at", "username", "outcome", "ip")
    list_filter = ("outcome",)
    search_fields = ("username", "ip")
