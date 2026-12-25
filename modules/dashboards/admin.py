from django.contrib import admin

from .models import Dashboard, IndicatorAlert, Snapshot, Widget


class WidgetInline(admin.TabularInline):
    model = Widget
    extra = 0
    fields = ("indicator", "title", "shape", "period", "width", "order", "target", "warn_at", "alert_at")


@admin.register(Dashboard)
class DashboardAdmin(admin.ModelAdmin):
    list_display = ("name", "entity", "owner", "visibility", "is_entity_default", "archived_at")
    list_filter = ("visibility", "entity")
    inlines = [WidgetInline]


@admin.register(IndicatorAlert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("indicator", "operator", "threshold", "entity", "owner", "is_active", "triggered")


@admin.register(Snapshot)
class SnapshotAdmin(admin.ModelAdmin):
    list_display = ("indicator", "entity", "day", "value")
    list_filter = ("indicator",)
