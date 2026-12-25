from django.urls import path

from . import views

urlpatterns = [
    path("fleet/references", views.ReferenceView.as_view(), name="fleet-references"),
    path("fleet/references/<str:kind>", views.ReferenceSaveView.as_view(), name="fleet-reference-save"),
    path("fleet/vehicles", views.VehicleListView.as_view(), name="fleet-vehicles"),
    path("fleet/vehicles/<uuid:pk>", views.VehicleView.as_view(), name="fleet-vehicle"),
    path("fleet/vehicles/<uuid:pk>/<str:step>", views.VehicleView.as_view(), name="fleet-vehicle-step"),
    path("fleet/incidents/<uuid:pk>/close", views.IncidentCloseView.as_view(), name="fleet-incident-close"),
    path("fleet/drivers", views.DriverView.as_view(), name="fleet-drivers"),
    path("fleet/deliveries", views.DeliveryListView.as_view(), name="fleet-deliveries"),
    path("fleet/deliveries/<uuid:pk>", views.DeliveryView.as_view(), name="fleet-delivery"),
    path("fleet/deliveries/<uuid:pk>/<str:step>", views.DeliveryView.as_view(), name="fleet-delivery-step"),
    path("fleet/rounds", views.RoundListView.as_view(), name="fleet-rounds"),
    path("fleet/rounds/<uuid:pk>", views.RoundView.as_view(), name="fleet-round"),
    path("fleet/rounds/<uuid:pk>/<str:step>", views.RoundView.as_view(), name="fleet-round-step"),
    path("fleet/my", views.MyRoundsView.as_view(), name="fleet-my"),
    path("fleet/positions", views.PositionsView.as_view(), name="fleet-positions"),
    path("fleet/vehicles/<uuid:pk>/positions", views.VehiclePositionsView.as_view(), name="fleet-vehicle-positions"),
    path("fleet/billing", views.BillingView.as_view(), name="fleet-billing"),
    path("fleet/reports/<str:code>", views.ReportView.as_view(), name="fleet-report"),
    path("fleet/track/<str:code>", views.track, name="fleet-track"),
]
