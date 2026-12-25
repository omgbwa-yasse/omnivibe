from django.contrib import admin

from .models import Mail


@admin.register(Mail)
class MailAdmin(admin.ModelAdmin):
    """Read-only in the admin: the register only changes through the module services."""
    list_display = ("number", "date", "direction", "subject", "status", "assigned_unit", "entity")
    list_filter = ("direction", "status", "priority", "entity")
    search_fields = ("number", "subject")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
