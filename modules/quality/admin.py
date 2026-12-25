from django.contrib import admin

from .models import Action, ManagementReview, NcCategory, NonConformity, Process, QualityObjective


@admin.register(NcCategory)
class NcCategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "entity", "default_severity", "is_active")


@admin.register(Process)
class ProcessAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "kind", "owner", "entity", "is_active")


@admin.register(QualityObjective)
class ObjectiveAdmin(admin.ModelAdmin):
    list_display = ("title", "process", "target", "direction", "frequency")


@admin.register(NonConformity)
class NonConformityAdmin(admin.ModelAdmin):
    list_display = ("number", "title", "source", "severity", "status", "entity")
    list_filter = ("status", "severity", "source")
    search_fields = ("number", "title")
    readonly_fields = ("number", "status", "closed_at")   # transitions only through services


@admin.register(Action)
class ActionAdmin(admin.ModelAdmin):
    list_display = ("number", "title", "kind", "status", "owner", "due_on", "effective")
    list_filter = ("status", "kind")
    readonly_fields = ("number", "status", "verified_by", "verified_at", "effective")


@admin.register(ManagementReview)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("title", "held_on", "status", "entity")
    readonly_fields = ("status", "inputs")
