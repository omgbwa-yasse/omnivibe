# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

U = r"[0-9a-f-]{36}"

urlpatterns = [
    path("budgets", api.budgets),
    path("budgets/lines", api.lines),
    path("budgets/lines/<uuid:pk>", api.line_detail),
    path("budgets/commitments", api.commitments),
    re_path(rf"^budgets/commitments/(?P<pk>{U})/(?P<action>consume|release)$", api.commitment_action),
    path("budgets/transfers", api.transfers),
    re_path(rf"^budgets/transfers/(?P<pk>{U})/(?P<action>approve|reject)$", api.transfer_action),
    path("budgets/check", api.check),
    path("budgets/<uuid:pk>", api.budget_detail),
    re_path(rf"^budgets/(?P<pk>{U})/(?P<action>submit|vote|reject|amend|close)$", api.budget_action),
]
