from django.urls import path

from omni.sector import module_urls

from . import services as s

urlpatterns = [path("studio_maps/views/<int:pk>/points", s.points_view, name="studio_maps_points")] + \
    module_urls("omni_studio_maps", "studio_maps", [])
