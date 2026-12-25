# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("billing/account", api.account),
    path("billing/subscription", api.subscription),
    path("billing/invoices/<uuid:pk>/pay", api.pay),
    path("billing/invoices/<uuid:pk>/pdf", api.invoice_pdf),
    path("billing/payments/<uuid:pk>/return", api.payment_return),
    path("billing/webhooks/<slug:gateway>", api.webhook),
    path("billing/operator/gateways", api.operator_gateways),
    path("billing/operator/gateways/<int:pk>/test", api.operator_gateway_test),
    path("billing/operator/overview", api.operator_overview),
    path("billing/operator/actions", api.operator_action),
]
