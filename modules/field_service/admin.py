from django.contrib import admin

from .models import FailureReason, Intervention, ServiceSite, ServiceType, Technician


@admin.register(ServiceType)
class ServiceTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "prefix", "kind", "duration_minutes", "skill", "requires_signature", "entity", "is_active")


@admin.register(FailureReason)
class FailureReasonAdmin(admin.ModelAdmin):
    list_display = ("code", "entity", "is_active")


@admin.register(Technician)
class TechnicianAdmin(admin.ModelAdmin):
    list_display = ("user", "unit", "entity", "is_active")


@admin.register(ServiceSite)
class ServiceSiteAdmin(admin.ModelAdmin):
    list_display = ("name", "customer", "city", "entity", "is_active")
    search_fields = ("name", "city")


@admin.register(Intervention)
class InterventionAdmin(admin.ModelAdmin):
    list_display = ("number", "title", "status", "priority", "technician", "scheduled_start", "entity")
    list_filter = ("status", "priority")
    search_fields = ("number", "title")
    readonly_fields = ("number", "status", "report_hash", "signed_at", "closed_at")   # transitions via services
