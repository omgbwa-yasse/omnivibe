from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.sector import module_urls

from . import services as s

urlpatterns = [path("tasks_kanban_dnd/board", s.board_view), path("tasks_kanban_dnd/move", csrf_exempt(s.move_view))] \
    + module_urls("omni_tasks_kanban_dnd", "tasks_kanban_dnd", [])
