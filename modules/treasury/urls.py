# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

urlpatterns = [
    path("treasury/position", api.position),
    path("treasury/accounts", api.accounts),
    path("treasury/accounts/<uuid:pk>", api.account_detail),
    path("treasury/accounts/<uuid:pk>/close", api.account_close),
    path("treasury/accounts/<uuid:pk>/statements", api.statements),
    path("treasury/accounts/<uuid:pk>/auto-reconcile", api.auto_reconcile),
    path("treasury/accounts/<uuid:pk>/count", api.cash_count),
    path("treasury/movements", api.movements),
    path("treasury/movements/<uuid:pk>/cancel", api.movement_cancel),
    path("treasury/transfers", api.transfers),
    re_path(r"^treasury/transfers/(?P<pk>[0-9a-f-]{36})/(?P<action>approve|reject)$", api.transfer_decide),
    path("treasury/lines/<int:pk>/reconcile", api.line_reconcile),
    path("treasury/lines/<int:pk>/unreconcile", api.line_unreconcile),
    path("treasury/categories", api.categories),
    path("treasury/rules", api.rules),
    path("treasury/forecast", api.forecast),
]
