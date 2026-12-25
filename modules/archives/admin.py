from django.contrib import admin

from .models import Document, FilingNode


class ReadOnly(admin.ModelAdmin):
    """Read-only: archives change through the module services (rights, checks, journal)."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FilingNode)
class FilingNodeAdmin(ReadOnly):
    list_display = ("code", "title", "retention_rule", "is_active", "entity")


@admin.register(Document)
class DocumentAdmin(ReadOnly):
    list_display = ("title", "node", "status", "disposal_due_on", "entity")
    list_filter = ("status", "entity")
