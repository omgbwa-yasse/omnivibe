from django.http import HttpResponse
from django.urls import path
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes

from omni.vertical import VResource

from . import services as s
from .models import ConditionCheck, Entry, Exhibition, Loan, Location, MuseumObject, Movement, ObjectName, Treatment
from .workflows import loan_flow, object_flow

M = "museum"
REF = ["code", "name", "order", "is_active"]
OW = ["entry_id", "object_name_id", "title", "description", "maker", "production_date", "production_place",
      "materials", "dimensions", "acquisition_method", "acquired_on", "acquisition_price", "provenance",
      "legal_title_checked", "sensitive", "insured_value", "published"]
R = [
    VResource(model=Location, endpoint=f"{M}/locations", module=M, label="Emplacements", group="Configuration",
              fields=["id", "entity_id", "code", "name", "parent_id", "kind", "climate_controlled"],
              writable=["code", "name", "parent_id", "kind", "climate_controlled"], filters={"kind", "parent_id"}),
    VResource(model=ObjectName, endpoint=f"{M}/object-names", module=M, label="Dénominations",
              fields=["id", "entity_id", *REF], writable=REF, filters={"is_active"}),
    VResource(model=Entry, endpoint=f"{M}/entries", module=M, label="Entrées", validate=s.validate_entry,
              fields=["id", "entity_id", "number", "depositor_id", "date", "reason", "description", "return_by"],
              writable=["depositor_id", "date", "reason", "description", "return_by"], filters={"reason"}),
    VResource(model=MuseumObject, endpoint=f"{M}/objects", module=M, label="Objets", workflow=object_flow,
              fields=["id", "entity_id", "inventory_number", *OW, "location_id", "status", "status_reason"],
              writable=OW, filters={"status", "object_name_id", "location_id", "inventory_number"},
              actions={"move": s.move}, action_perms=("move_museumobject",)),
    VResource(model=Movement, endpoint=f"{M}/movements", module=M, label="Mouvements",
              fields=["id", "entity_id", "obj_id", "from_location_id", "to_location_id", "moved_at", "reason"],
              writable=[], filters={"obj_id"}),
    VResource(model=ConditionCheck, endpoint=f"{M}/conditions", module=M, label="Constats d'état",
              fields=["id", "entity_id", "obj_id", "date", "condition", "notes", "treatment_needed"],
              writable=["obj_id", "date", "condition", "notes", "treatment_needed"], filters={"obj_id", "condition"}),
    VResource(model=Treatment, endpoint=f"{M}/treatments", module=M, label="Restaurations",
              fields=["id", "entity_id", "obj_id", "conservator", "start", "end", "description", "cost"],
              writable=["obj_id", "conservator", "start", "end", "description", "cost"], filters={"obj_id"}),
    VResource(model=Loan, endpoint=f"{M}/loans", module=M, label="Prêts", workflow=loan_flow, validate=s.validate_loan,
              fields=["id", "entity_id", "number", "direction", "partner_id", "purpose", "start", "end",
                      "insurance_reference", "agreement_signed", "status", "status_reason"],
              writable=["direction", "partner_id", "purpose", "start", "end", "insurance_reference",
                        "agreement_signed"], filters={"direction", "status"}),
    VResource(model=Exhibition, endpoint=f"{M}/exhibitions", module=M, label="Expositions",
              validate=s.validate_exhibition,
              fields=["id", "entity_id", "title", "start", "end", "location_id", "curator"],
              writable=["title", "start", "end", "location_id", "curator"], filters={"location_id"},
              actions={"add_objects": s.add_objects}),
]


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
def lido_view(request, entity_id: int):
    from omni.core.permissions import ensure_perm
    ensure_perm(request.user, f"{M}.view_museumobject", entity_id=entity_id)
    return HttpResponse(s.export_lido(entity_id=entity_id, only_published=request.GET.get("all") != "1"),
                        content_type="application/xml")


urlpatterns = [u for r in R for u in r.urls()] + [path(f"{M}/lido/<int:entity_id>", lido_view)]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/museum)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("museum", "objects", "movements", "exhibitions", "loans")
