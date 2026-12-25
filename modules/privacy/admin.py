from django.contrib import admin

from .models import DataCategory, Processing


@admin.register(DataCategory)
class DataCategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "sensitive", "entity", "is_active")


@admin.register(Processing)
class ProcessingAdmin(admin.ModelAdmin):
    """Read-only: the record changes through services (journal). Requests and breaches are not exposed here (RG14)."""
    list_display = ("number", "name", "legal_basis", "status", "entity")
    list_filter = ("status", "legal_basis")
    search_fields = ("number", "name")
    fields = ("number", "name", "legal_basis", "status", "entity")
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
