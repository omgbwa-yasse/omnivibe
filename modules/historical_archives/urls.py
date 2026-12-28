"""API and generic screens of module 136 (/apps/historical_archives), grouped by sub-domain; plus the file,
interoperability and report routes (docs/api.md)."""

import functools
import json

from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied, ensure_perm, has_perm
from omni.vertical import REGISTRY, VResource, _error

from . import (
    i18n,  # noqa: F401  (French labels of the screens)
    interop,
)
from . import services as s
from .models import (
    Accession,
    AccessRule,
    Building,
    Carrier,
    Cart,
    CartEntry,
    ConditionReport,
    Container,
    ContainerType,
    Creator,
    CreatorRelation,
    DescriptionLevel,
    DescriptionUnit,
    DigitalObject,
    EnvironmentReading,
    ExhibitionLoan,
    FileFormat,
    FixityCheck,
    IndexTerm,
    LoanItem,
    MediumType,
    PreservationAction,
    Reader,
    ReaderCategory,
    ReadingRequest,
    ReproductionOrder,
    ReproductionType,
    Room,
    Shelf,
    TransferLine,
    TransferSlip,
    Treatment,
    TreatmentType,
    UnitIndex,
    Weeding,
)
from .workflows import (
    accession_flow,
    loan_flow,
    preservation_flow,
    reader_flow,
    reproduction_flow,
    request_flow,
    slip_flow,
    treatment_flow,
    unit_flow,
    weeding_flow,
)

M = "historical_archives"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


def guard(perm: str, fn):
    """Custom actions check their right like transitions do."""

    @functools.wraps(fn)
    def run(obj, actor, data):
        ensure_perm(actor, f"{M}.{perm}", entity_id=obj.entity_id)
        return fn(obj, actor, data)

    return run


def res(model, slug, label, group, fields, writable=(), **kw):
    kw.setdefault("filters", set())
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=[*BASE, *fields], writable=list(writable), **kw))


DESC, ENTRY, STORE, MEDIA, CONS, READ, REFS = ("Description", "Entrées", "Magasins", "Supports et fichiers",
                                               "Conservation", "Salle de lecture", "Référentiels")

# SD05 Description
UNIT_W = ["reference_code", "title", "date_text", "date_start", "date_end", "level_id", "parent_id", "extent",
          "extent_linear_m", "creator_id", "admin_history", "archival_history", "accession_id", "scope_content",
          "appraisal", "accruals", "arrangement", "access_rule_id", "access_note", "reference_date",
          "reproduction_conditions", "language", "physical_characteristics", "finding_aids", "originals_location",
          "copies_location", "related_units", "publication_note", "note", "archivist_note", "rules",
          "description_date", "personal_data", "container_id", "order"]
res(DescriptionUnit, "units", "Unités de description", DESC, [*UNIT_W, "open_on", "status", "status_reason"], UNIT_W,
    workflow=unit_flow, validate=s.validate_unit, ordering="reference_code",
    filters={"status", "level_id", "parent_id", "creator_id", "accession_id", "reference_code", "title"},
    actions={"finding_aid": guard("view_descriptionunit", s.finding_aid),
             "add_terms": guard("change_descriptionunit", s.add_terms)}, action_perms=("report",))
res(UnitIndex, "unit-index", "Indexation", DESC, ["unit_id", "term_id"], ["unit_id", "term_id"],
    filters={"unit_id", "term_id"})
CREATOR_W = ["identifier", "kind", "name", "other_names", "dates_of_existence", "history", "places", "legal_status",
             "functions", "mandates", "internal_structure", "contact_id", "sources"]
res(Creator, "creators", "Producteurs (ISAAR)", DESC, CREATOR_W, CREATOR_W, ordering="name",
    filters={"kind", "name", "identifier"})
res(CreatorRelation, "creator-relations", "Relations entre producteurs", DESC,
    ["creator_id", "related_id", "kind", "description", "dates"],
    ["creator_id", "related_id", "kind", "description", "dates"], filters={"creator_id"})

# SD04 Entries
ACC_W = ["method", "date", "source_id", "creator_id", "title", "description", "date_range", "extent_linear_m",
         "extent_items", "extent_mb", "agreement_signed", "conditions", "deposit_until", "price"]
res(Accession, "accessions", "Registre des entrées", ENTRY,
    ["number", *ACC_W, "status", "status_reason", "received_at", "processed_at"], ACC_W, workflow=accession_flow,
    validate=s.validate_accession, ordering="-date",
    numbering={"setting": "numbering.accession_pattern", "name": "accession", "date_field": "date"},
    filters={"status", "method", "date", "creator_id"})
SLIP_W = ["source", "service", "creator_id", "accession_id", "parent_unit_id", "proposed_on", "notes"]
res(TransferSlip, "transfer-slips", "Bordereaux de versement", ENTRY,
    ["number", *SLIP_W, "status", "status_reason", "received_at", "checked_at", "accepted_at", "integrated_at"],
    SLIP_W, workflow=slip_flow, ordering="-proposed_on",
    numbering={"setting": "numbering.slip_pattern", "name": "slip", "date_field": "proposed_on"},
    filters={"status", "source", "proposed_on"})
LINE_W = ["slip_id", "title", "date_range", "date_end", "medium_type_id", "quantity", "box_ref"]
res(TransferLine, "transfer-lines", "Lignes de bordereau", ENTRY,
    [*LINE_W, "filename", "size", "expected_sha256", "received_sha256", "fixity", "unit_id"], LINE_W,
    validate=s.validate_line, filters={"slip_id", "fixity"})
res(Weeding, "weedings", "Éliminations (tri)", ENTRY,
    ["number", "accession_id", "description", "extent_linear_m", "justification", "visa_authority",
     "visa_reference", "status", "status_reason", "done_at"],
    ["accession_id", "description", "extent_linear_m", "justification", "visa_authority", "visa_reference"],
    workflow=weeding_flow, numbering={"setting": "numbering.weeding_pattern", "name": "weeding"},
    filters={"status", "accession_id"})

# SD03 Stores
res(Building, "buildings", "Bâtiments", STORE, [*REF, "address"], [*REF, "address"])
ROOM_W = [*REF, "building_id", "floor", "kind", "temperature_target", "humidity_target"]
res(Room, "rooms", "Salles", STORE, ROOM_W, ROOM_W, filters={"building_id", "kind"})
SHELF_W = [*REF, "room_id", "bays", "shelves_per_bay", "length_m"]
res(Shelf, "shelves", "Rayonnages", STORE, SHELF_W, SHELF_W, filters={"room_id"},
    actions={"occupancy": guard("view_shelf", s.occupancy)})
CONT_W = ["code", "barcode", "container_type_id", "shelf_id", "bay", "level", "position", "accession_id"]
res(Container, "containers", "Contenants", STORE, [*CONT_W, "status"], CONT_W, validate=s.validate_container,
    filters={"shelf_id", "container_type_id", "barcode", "accession_id"},
    actions={"move": guard("move_container", s.move_container)}, action_perms=("move_container",))
res(EnvironmentReading, "environment", "Relevés climatiques", STORE,
    ["room_id", "measured_at", "temperature", "humidity", "out_of_range"],
    ["room_id", "measured_at", "temperature", "humidity"], validate=s.validate_reading, ordering="-measured_at",
    filters={"room_id", "out_of_range"})
res(Cart, "carts", "Chariots", STORE, ["name", "owner_id", "is_public"], ["name", "is_public"],
    actions={"add": guard("change_cart", s.cart_add), "move": guard("move_container", s.cart_move),
             "clear": guard("change_cart", s.cart_clear)})
res(CartEntry, "cart-entries", "Contenu des chariots", STORE, ["cart_id", "unit_id", "carrier_id", "container_id"],
    ["cart_id", "unit_id", "carrier_id", "container_id"], filters={"cart_id"})

# SD06 Carriers and files
CAR_W = ["unit_id", "medium_type_id", "label", "barcode", "quantity", "container_id", "is_original", "made_year",
         "brand", "capacity", "condition"]
res(Carrier, "carriers", "Supports", MEDIA, [*CAR_W, "extraction", "extracted_at", "location_status"], CAR_W,
    validate=s.validate_carrier,
    filters={"unit_id", "medium_type_id", "extraction", "location_status", "condition", "container_id"},
    actions={"extraction_failed": guard("extract_carrier", s.extraction_failed)}, action_perms=("extract_carrier",))
res(DigitalObject, "digital-objects", "Fichiers numériques", MEDIA,
    ["unit_id", "carrier_id", "derived_from_id", "origin", "role", "filename", "mime_type", "file_format_id", "size",
     "sha256", "fixity_checked_at", "fixity_ok", "views"], ["role", "file_format_id"],
    filters={"unit_id", "origin", "fixity_ok", "file_format_id", "carrier_id"},
    actions={"verify": guard("view_digitalobject", s.verify_fixity)})
res(FixityCheck, "fixity-checks", "Contrôles d'intégrité", MEDIA,
    ["digital_object_id", "checked_at", "ok", "found_sha256", "message"], [], filters={"digital_object_id", "ok"})
res(PreservationAction, "preservation", "Migrations et préservation", MEDIA,
    ["source_id", "carrier_id", "target_format_id", "planned_on", "tool", "result_id", "status", "status_reason",
     "done_at"], ["source_id", "carrier_id", "target_format_id", "planned_on", "tool"],
    workflow=preservation_flow, validate=s.validate_preservation, filters={"status", "carrier_id", "source_id"})

# SD07 Conservation
res(ConditionReport, "condition-reports", "Constats d'état", CONS,
    ["carrier_id", "date", "condition", "damage", "priority", "recommendation", "surveyor"],
    ["carrier_id", "date", "condition", "damage", "priority", "recommendation", "surveyor"],
    validate=s.validate_report, ordering="-date", filters={"carrier_id", "condition", "priority"})
TR_W = ["carrier_id", "treatment_type_id", "report_id", "conservator", "start", "end", "description", "cost",
        "condition_after"]
res(Treatment, "treatments", "Traitements de conservation", CONS, [*TR_W, "status", "status_reason"], TR_W,
    workflow=treatment_flow, filters={"status", "carrier_id", "treatment_type_id"})
res(ExhibitionLoan, "loans", "Prêts pour exposition", CONS,
    ["number", "borrower_id", "purpose", "start", "end", "insured_value", "agreement_signed", "status",
     "status_reason"], ["borrower_id", "purpose", "start", "end", "insured_value", "agreement_signed"],
    workflow=loan_flow, validate=s.validate_loan, numbering={"setting": "numbering.loan_pattern", "name": "loan",
                                                             "date_field": "start"},
    filters={"status", "borrower_id"})
res(LoanItem, "loan-items", "Supports prêtés", CONS, ["loan_id", "carrier_id", "condition_out", "condition_back"],
    ["loan_id", "carrier_id", "condition_out", "condition_back"], validate=s.validate_loan_item, filters={"loan_id"})

# SD08 Reading room
READER_W = ["contact_id", "category_id", "id_document", "research_topic", "valid_until", "rules_accepted"]
res(Reader, "readers", "Lecteurs", READ, ["card_number", *READER_W, "status", "status_reason"], READER_W,
    workflow=reader_flow, validate=s.validate_reader, filters={"status", "category_id", "card_number"})
REQ_W = ["reader_id", "unit_id", "carrier_id", "wanted_on", "derogation", "derogation_ref"]
res(ReadingRequest, "requests", "Communications", READ,
    ["number", *REQ_W, "surrogate_only", "status", "status_reason", "delivered_at", "due_back", "returned_at"],
    REQ_W, workflow=request_flow, validate=s.validate_request, ordering="-wanted_on",
    numbering={"setting": "numbering.request_pattern", "name": "request", "date_field": "wanted_on"},
    filters={"status", "reader_id", "unit_id", "wanted_on"}, action_perms=("derogate_readingrequest",))
REPRO_W = ["reader_id", "unit_id", "reproduction_type_id", "pages", "purpose"]
res(ReproductionOrder, "reproductions", "Reproductions", READ, ["number", *REPRO_W, "amount", "status",
                                                                "status_reason"],
    REPRO_W, workflow=reproduction_flow, validate=s.validate_reproduction,
    numbering={"setting": "numbering.reproduction_pattern", "name": "reproduction"},
    filters={"status", "reader_id"})

# SD01 Reference lists
res(DescriptionLevel, "levels", "Niveaux de description", REFS, [*REF, "rank"], [*REF, "rank"])
MED_W = [*REF, "family", "holds_data", "lifespan_years", "temperature_min", "temperature_max", "humidity_min",
         "humidity_max", "reader_required", "reader_available", "obsolescence_risk", "migration_target"]
res(MediumType, "medium-types", "Types de supports", REFS, MED_W, MED_W, filters={"family", "is_active"})
res(AccessRule, "access-rules", "Délais de communicabilité", REFS, [*REF, "delay_years", "basis", "legal_reference"],
    [*REF, "delay_years", "basis", "legal_reference"])
TERM_W = [*REF, "kind", "broader_id", "alt_labels", "scope_note", "uri"]
res(IndexTerm, "terms", "Thésaurus", REFS, TERM_W, TERM_W, filters={"kind", "broader_id", "is_active"})
CT_W = [*REF, "width_cm", "depth_cm", "height_cm", "linear_m"]
res(ContainerType, "container-types", "Types de contenants", REFS, CT_W, CT_W)
FF_W = [*REF, "puid", "mime_type", "extensions", "preservation_risk", "is_preferred", "migrate_to_id"]
res(FileFormat, "file-formats", "Formats de fichiers", REFS, FF_W, FF_W, filters={"preservation_risk"})
res(ReaderCategory, "reader-categories", "Catégories de lecteurs", REFS, [*REF, "daily_limit", "may_reproduce"],
    [*REF, "daily_limit", "may_reproduce"])
res(TreatmentType, "treatment-types", "Types de traitements", REFS, REF, REF)
res(ReproductionType, "reproduction-types", "Types de reproductions", REFS, [*REF, "unit_price"],
    [*REF, "unit_price"])


# ── File, interoperability and report routes ──────────────────────────────────────────────────


def _wrap(fn):
    """Authenticated view; rule, permission and lookup errors become JSON errors."""
    @csrf_exempt
    @functools.wraps(fn)
    def view(request, *args, **kw):
        from django.core.exceptions import ObjectDoesNotExist, ValidationError

        from omni.api import _auth
        if denied := _auth(request):
            return denied
        try:
            return fn(request, *args, **kw)
        except ObjectDoesNotExist:
            return JsonResponse({"message": "Not found"}, status=404)
        except (PermissionDenied, ValidationError) as e:
            return _error(e)
    return view


def _unit(request, pk: int, perm: str = "view_descriptionunit") -> DescriptionUnit:
    u = DescriptionUnit.objects.select_related("level", "creator").get(pk=pk)
    ensure_perm(request.user, f"{M}.{perm}", entity_id=u.entity_id)
    return u


@_wrap
def upload_view(request):
    """POST multipart: unit_id, file, origin (born, digitization, extraction), carrier_id (extraction)."""
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    u = _unit(request, int(request.POST["unit_id"]), "change_descriptionunit")
    f = request.FILES["file"]
    carrier = None
    if cid := request.POST.get("carrier_id"):
        carrier = Carrier.objects.get(pk=int(cid), entity_id=u.entity_id, unit=u)
        ensure_perm(request.user, f"{M}.extract_carrier", entity_id=u.entity_id)
    origin = request.POST.get("origin") or ("extraction" if carrier else "born")
    obj = s.add_digital_object(unit=u, filename=f.name, content=f.read(), mime_type=f.content_type or "",
                               actor=request.user, origin=origin, carrier=carrier)
    return JsonResponse({"id": obj.pk, "sha256": obj.sha256, "size": obj.size}, status=201)


@_wrap
def content_view(request, pk: int):
    """GET the file of a digital object: open units, or the right to see closed ones (RG23)."""
    o = DigitalObject.objects.select_related("unit").get(pk=pk)
    ensure_perm(request.user, f"{M}.view_digitalobject", entity_id=o.entity_id)
    if not s.is_open(o.unit) and not has_perm(request.user, f"{M}.derogate_readingrequest", entity_id=o.entity_id):
        return JsonResponse({"message": "Not open to access yet."}, status=403)
    data = s.storage.read(o.entity_id, o.provider, o.storage_ref)
    DigitalObject.objects.filter(pk=o.pk).update(views=o.views + 1)
    resp = HttpResponse(data, content_type=o.mime_type or "application/octet-stream")
    resp["Content-Disposition"] = f'attachment; filename="{o.filename}"'
    return resp


@_wrap
def ead_view(request, pk: int):
    """GET: EAD 2002 of the unit and its descendants. POST {xml}: import an EAD file under the unit."""
    if request.method == "POST":
        u = _unit(request, pk, "add_descriptionunit")
        body = json.loads(request.body or b"{}") if request.content_type == "application/json" else {}
        xml = body.get("xml") or (request.FILES["file"].read() if "file" in request.FILES else b"")
        return JsonResponse(interop.import_ead(entity_id=u.entity_id, xml=xml, parent=u, actor=request.user),
                            status=201)
    u = _unit(request, pk)
    return HttpResponse(interop.export_ead(u), content_type="application/xml")


@_wrap
def eac_view(request, pk: int):
    c = Creator.objects.get(pk=pk)
    ensure_perm(request.user, f"{M}.view_creator", entity_id=c.entity_id)
    return HttpResponse(interop.export_eac(c), content_type="application/xml")


@_wrap
def dc_view(request, entity_id: int):
    """OAI Dublin Core of the published units (harvesting by the portal or a national catalogue)."""
    ensure_perm(request.user, f"{M}.view_descriptionunit", entity_id=entity_id)
    units = DescriptionUnit.objects.filter(entity_id=entity_id, status="published").select_related("level",
                                                                                                    "creator")
    return HttpResponse(interop.export_dublin_core(units), content_type="application/xml")


REPORTS = {
    "carriers-at-risk": lambda e, y: s.carriers_at_risk(e),
    "accessions": lambda e, y: s.accession_register(e, y),
    "reading-room": lambda e, y: s.reading_room_stats(e, y),
    "holdings": lambda e, y: s.holdings(e),
    "shelves": lambda e, y: [s.shelf_occupancy(x) for x in Shelf.objects.filter(entity_id=e, is_active=True)],
}


@_wrap
def report_view(request, code: str):
    entity_id = int(request.GET["entity"])
    ensure_perm(request.user, f"{M}.report", entity_id=entity_id)
    if code not in REPORTS:
        return JsonResponse({"message": "Unknown report"}, status=404)
    year = int(request.GET.get("year") or timezone.localdate().year)
    return JsonResponse({"report": code, "rows": REPORTS[code](entity_id, year)}, json_dumps_params={"default": str})


urlpatterns = [u for r in R for u in r.urls()] + [
    path(f"{M}/files/upload", upload_view),
    path(f"{M}/files/<int:pk>/content", content_view),
    path(f"{M}/ead/<int:pk>", ead_view),
    path(f"{M}/eac/<int:pk>", eac_view),
    path(f"{M}/dublin-core/<int:entity_id>", dc_view),
    path(f"{M}/reports/<slug:code>", report_view),
]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/historical_archives)

assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("historical_archives", "units", "accessions", "requests", "readers")
