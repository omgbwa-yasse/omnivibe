from django.contrib import admin

from .models import Tax, TaxGroup, TaxRate


class RateInline(admin.TabularInline):
    model = TaxRate
    extra = 0


@admin.register(Tax)
class TaxAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "kind", "scope", "entity", "archived_at")
    list_filter = ("kind", "scope")
    inlines = [RateInline]


admin.site.register(TaxGroup)
