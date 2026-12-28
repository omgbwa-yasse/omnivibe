from django.urls import path

from . import services as s

urlpatterns = [path("evidential_archiving/status", s.status_view, name="evidential_archiving_status"),
               path("evidential_archiving/documents/<uuid:document_id>/attestation", s.attestation_view,
                    name="evidential_archiving_attestation")]
