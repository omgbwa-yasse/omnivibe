# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import views

urlpatterns = [
    path("webhooks", views.webhooks),
    path("webhooks/events", views.events),
    path("webhooks/<int:pk>", views.webhook_detail),
    path("webhooks/<int:pk>/rotate", views.rotate),
    path("webhooks/<int:pk>/ping", views.ping),
    path("webhooks/<int:pk>/deliveries", views.deliveries),
]
