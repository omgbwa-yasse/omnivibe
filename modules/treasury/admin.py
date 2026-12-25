from django.contrib import admin

from .models import BankStatement, CashAccount, CashCount, CashMovement, InternalTransfer


@admin.register(CashAccount)
class CashAccountAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "kind", "currency", "entity", "closed_at")
    exclude = ("account_number",)          # sensitive


@admin.register(CashMovement)
class CashMovementAdmin(admin.ModelAdmin):
    list_display = ("date", "account", "amount", "label", "state")
    list_filter = ("state", "account")

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register([InternalTransfer, BankStatement, CashCount])
