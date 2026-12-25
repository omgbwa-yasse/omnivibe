from django.contrib import admin

from .models import Account, FiscalYear, Journal, JournalEntry, JournalLine, Ledger


class LineInline(admin.TabularInline):
    model = JournalLine
    extra = 0

    def has_change_permission(self, request, obj=None):
        return obj is None or obj.state == JournalEntry.State.DRAFT


@admin.register(JournalEntry)
class EntryAdmin(admin.ModelAdmin):
    list_display = ("number", "date", "journal", "label", "state")
    list_filter = ("state", "journal")
    inlines = [LineInline]

    def has_delete_permission(self, request, obj=None):
        return obj is None or obj.state == JournalEntry.State.DRAFT


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "kind", "nature", "ledger", "is_active")
    search_fields = ("code", "name")


admin.site.register([Ledger, Journal, FiscalYear])
