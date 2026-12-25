from django.contrib import admin

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Read-only: tasks change through the module services (rights, journal, events)."""
    list_display = ("title", "status", "assignee", "unit", "due_on", "entity")
    list_filter = ("status", "priority", "entity")
    search_fields = ("title",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
