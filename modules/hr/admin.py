from django.contrib import admin

from .models import Contract, Employee


class ReadOnly(admin.ModelAdmin):
    """Read-only: HR records change through the module services (rights, journal, events)."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Employee)
class EmployeeAdmin(ReadOnly):
    list_display = ("number", "last_name", "first_names", "status", "unit", "entity")
    list_filter = ("status", "entity")
    search_fields = ("number", "last_name", "first_names")
    exclude = ("social_security_number", "id_number", "bank_account", "mobile_money")


@admin.register(Contract)
class ContractAdmin(ReadOnly):
    list_display = ("number", "employee", "contract_type", "status", "starts_on", "ends_on")
    list_filter = ("status", "entity")
    exclude = ("base_salary",)
