# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

urlpatterns = [
    path("org/tree", api.tree),
    path("org/units", api.units),
    path("org/units/<int:pk>", api.unit_detail),
    re_path(r"^org/units/(?P<pk>\d+)/(?P<action>archive|restore)$", api.unit_action),
    path("org/positions", api.positions),
    path("org/positions/<int:pk>", api.position_detail),
    re_path(r"^org/positions/(?P<pk>\d+)/(?P<action>archive|restore)$", api.position_action),
    path("org/assignments", api.assignments),
    path("org/assignments/<int:pk>/end", api.assignment_end),
    path("org/entities/<int:pk>", api.entity_detail),
]
