from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import ExportSchedule

urlpatterns = [path("dashboards_export/<uuid:pk>/<str:fmt>", s.export_view, name="dashboards_export_file")] + \
    module_urls("omni_dashboards_export", "dashboards_export", [(ExportSchedule, "send_now", s.send_now)])
