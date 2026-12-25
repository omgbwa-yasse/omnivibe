from django.urls import path

from . import views

urlpatterns = [
    path("ohs/<str:kind>/<uuid:pk>/attachments", views.attachments_add, name="ohs-attachments-add"),
    path("ohs/me", views.me, name="ohs-me"),
    path("ohs/dashboard", views.dashboard, name="ohs-dashboard"),
    path("ohs/references", views.references, name="ohs-references"),
    path("ohs/sites/<uuid:pk>/zones", views.zones, name="ohs-zones"),
    path("ohs/hazards", views.hazards, name="ohs-hazards"),
    path("ohs/hazards/export", views.hazards_export, name="ohs-hazards-export"),
    path("ohs/hazards/pdf", views.hazards_pdf, name="ohs-hazards-pdf"),
    path("ohs/attachments/<uuid:pk>", views.attachment, name="ohs-attachment"),
    path("ohs/hazards/<uuid:pk>", views.hazard_detail, name="ohs-hazard"),
    path("ohs/hazards/<uuid:pk>/<str:action>", views.hazard_detail, name="ohs-hazard-action"),
    path("ohs/incidents", views.incidents, name="ohs-incidents"),
    path("ohs/incidents/<uuid:pk>", views.incident_detail, name="ohs-incident"),
    path("ohs/incidents/<uuid:pk>/<str:action>", views.incident_detail, name="ohs-incident-action"),
    path("ohs/victims/<uuid:pk>", views.victim_detail, name="ohs-victim"),
    path("ohs/actions", views.actions, name="ohs-actions"),
    path("ohs/ppe", views.ppe, name="ohs-ppe"),
    path("ohs/ppe/<uuid:pk>/<str:action>", views.ppe_action, name="ohs-ppe-action"),
    path("ohs/inspections", views.inspections, name="ohs-inspections"),
    path("ohs/inspections/<uuid:pk>/<str:action>", views.inspection_action, name="ohs-inspection-action"),
    path("ohs/permits", views.permits, name="ohs-permits"),
    path("ohs/permits/<uuid:pk>/<str:action>", views.permit_action, name="ohs-permit-action"),
    path("ohs/config", views.config, name="ohs-config"),
    path("ohs/config/defaults", views.install_defaults, name="ohs-defaults"),
]
