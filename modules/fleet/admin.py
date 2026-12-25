from django.contrib import admin

from .models import DocumentType, Vehicle, VehicleType, Zone


@admin.register(VehicleType, DocumentType, Zone)
class ReferenceAdmin(admin.ModelAdmin):
    list_display = ("code", "entity", "is_active")


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    """Read-only: vehicles change through services (journal). Deliveries are not exposed here (personal data)."""
    list_display = ("plate", "type", "status", "odometer", "entity")
    list_filter = ("status",)
    search_fields = ("plate", "vin")
    fields = ("plate", "type", "make", "model", "status", "odometer", "entity")
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
