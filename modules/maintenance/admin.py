from django.contrib import admin

from .models import Equipment, MaintenanceRequest, WorkOrder


class ReadOnly(admin.ModelAdmin):
    """Changes go through the services (rights, journal, events)."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Equipment)
class EquipmentAdmin(ReadOnly):
    list_display = ("code", "name", "status", "site", "entity")
    search_fields = ("code", "name", "serial_number")


@admin.register(WorkOrder)
class WorkOrderAdmin(ReadOnly):
    list_display = ("number", "title", "kind", "status", "technician", "entity")
    list_filter = ("status", "kind")


@admin.register(MaintenanceRequest)
class RequestAdmin(ReadOnly):
    list_display = ("number", "status", "urgency", "entity")
