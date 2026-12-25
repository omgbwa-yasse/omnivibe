from django.contrib import admin

from .models import Audit, AuditableArea, AuditType


@admin.register(AuditType)
class AuditTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "prefix", "entity", "is_active")


@admin.register(AuditableArea)
class AuditableAreaAdmin(admin.ModelAdmin):
    list_display = ("code", "risk", "last_audit_on", "entity", "is_active")


@admin.register(Audit)
class AuditAdmin(admin.ModelAdmin):
    """Read-only list: working papers are reserved to the team (RG11) and change only through services."""
    list_display = ("number", "status", "entity")
    list_filter = ("status",)
    search_fields = ("number",)
    fields = ("number", "status", "entity")
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
