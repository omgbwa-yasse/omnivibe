from django.contrib import admin

from .models import Asset, License, Ticket


class ReadOnly(admin.ModelAdmin):
    """Changes go through the services (rights, journal, events)."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Ticket)
class TicketAdmin(ReadOnly):
    list_display = ("number", "title", "status", "priority", "assignee", "entity")
    list_filter = ("status", "priority")


@admin.register(Asset)
class AssetAdmin(ReadOnly):
    list_display = ("tag", "name", "status", "holder", "entity")
    search_fields = ("tag", "name", "serial_number")


@admin.register(License)
class LicenseAdmin(ReadOnly):
    list_display = ("software", "kind", "seats", "expires_on", "entity")
    exclude = ("license_key",)
