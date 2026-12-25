from django.contrib import admin

from .models import Jurisdiction, Matter, MatterType


@admin.register(MatterType)
class MatterTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "prefix", "kind", "review_days", "entity", "is_active")


@admin.register(Jurisdiction)
class JurisdictionAdmin(admin.ModelAdmin):
    list_display = ("code", "entity", "is_active")


@admin.register(Matter)
class MatterAdmin(admin.ModelAdmin):
    """Read-only list: matters may be confidential (RG02) and change only through services."""
    list_display = ("number", "kind", "status", "confidential", "entity")
    list_filter = ("status", "kind")
    search_fields = ("number",)
    fields = ("number", "kind", "status", "confidential", "entity")
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
