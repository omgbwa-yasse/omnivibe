from django.urls import path

from . import views

P = "recruitment/"

urlpatterns = [
    path(P + "me", views.me, name="recruitment-me"),
    path(P + "lists", views.lists, name="recruitment-lists"),
    path(P + "requisitions", views.requisitions, name="recruitment-requisitions"),
    path(P + "requisitions/<uuid:pk>", views.requisition_detail, name="recruitment-requisition"),
    path(P + "requisitions/<uuid:pk>/<str:action>", views.requisition_action, name="recruitment-requisition-action"),
    path(P + "openings", views.openings, name="recruitment-openings"),
    path(P + "openings/<uuid:pk>", views.opening_detail, name="recruitment-opening"),
    path(P + "openings/<uuid:pk>/applications", views.opening_apply, name="recruitment-apply"),
    path(P + "openings/<uuid:pk>/refer", views.opening_refer, name="recruitment-refer"),
    path(P + "openings/<uuid:pk>/apply-internal", views.opening_internal, name="recruitment-internal-apply"),
    path(P + "openings/<uuid:pk>/import", views.opening_import, name="recruitment-import"),
    path(P + "openings/<uuid:pk>/<str:action>", views.opening_action, name="recruitment-opening-action"),
    path(P + "internal", views.internal, name="recruitment-internal"),
    path(P + "candidates", views.candidates, name="recruitment-candidates"),
    path(P + "candidates/<uuid:pk>", views.candidate_detail, name="recruitment-candidate"),
    path(P + "candidates/<uuid:pk>/documents", views.candidate_documents, name="recruitment-documents"),
    path(P + "candidates/<uuid:pk>/consents", views.candidate_consent, name="recruitment-consent"),
    path(P + "candidates/<uuid:pk>/pool", views.candidate_pool, name="recruitment-pool"),
    path(P + "candidates/<uuid:pk>/export", views.candidate_export, name="recruitment-export"),
    path(P + "candidates/<uuid:pk>/messages", views.candidate_message, name="recruitment-message"),
    path(P + "messages/<uuid:pk>/sent", views.message_sent, name="recruitment-message-sent"),
    path(P + "documents/<uuid:pk>", views.document, name="recruitment-document"),
    path(P + "applications/bulk", views.applications_bulk, name="recruitment-bulk"),
    path(P + "applications/<uuid:pk>", views.application_detail, name="recruitment-application"),
    path(P + "applications/<uuid:pk>/<str:action>", views.application_action, name="recruitment-application-action"),
    path(P + "interviews/<uuid:pk>/ics", views.interview_ics, name="recruitment-ics"),
    path(P + "interviews/<uuid:pk>/<str:action>", views.interview_action, name="recruitment-interview-action"),
    path(P + "offers/<uuid:pk>", views.offer_detail, name="recruitment-offer"),
    path(P + "offers/<uuid:pk>/pdf", views.offer_pdf, name="recruitment-offer-pdf"),
    path(P + "offers/<uuid:pk>/<str:action>", views.offer_action, name="recruitment-offer-action"),
    path(P + "hire-form", views.hire_form, name="recruitment-hire-form"),
    path(P + "reference/<str:kind>", views.reference, name="recruitment-reference"),
    path(P + "reports/<str:name>", views.report, name="recruitment-report"),
    path(P + "config", views.config, name="recruitment-config"),
    path(P + "config/defaults", views.install_defaults, name="recruitment-defaults"),
]
