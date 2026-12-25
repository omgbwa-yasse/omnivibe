# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("analytic/axes", api.axes),
    path("analytic/axes/<int:pk>", api.axis_detail),
    path("analytic/sections", api.sections),
    path("analytic/sections/<uuid:pk>", api.section_detail),
    path("analytic/rules", api.rules),
    path("analytic/rules/<uuid:pk>", api.rule_detail),
    path("analytic/lines", api.lines),
    path("analytic/report", api.report),
    path("analytic/unallocated", api.unallocated),
    path("analytic/journal-lines/<int:line_id>/allocate", api.allocate),
    path("analytic/rebuild", api.rebuild),
    path("analytic/preview", api.preview),
]
