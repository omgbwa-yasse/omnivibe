from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import CustomIndicator

urlpatterns = [path("dashboards_studio/boards/<uuid:pk>/layout", s.layout_view, name="dashboards_studio_layout"),
               path("dashboards_studio/sources", s.sources_view, name="dashboards_studio_sources")] + \
    module_urls("omni_dashboards_studio", "dashboards_studio", [(CustomIndicator, "preview", s.preview)])
