from django.contrib import admin

from .models import Contact


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    """Read-only: contacts change through the module services (rights, journal, events)."""
    list_display = ("name", "kind", "email", "city", "entity", "archived_at")
    list_filter = ("kind", "entity")
    search_fields = ("name", "email", "phone")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
