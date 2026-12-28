from django.urls import path

from . import services as s

urlpatterns = [path("workflows_visual_editor/definitions/<int:pk>/graph", s.graph_view, name="wve_graph"),
               path("workflows_visual_editor/definitions/<int:pk>/bpmn", s.bpmn_view, name="wve_bpmn")]
