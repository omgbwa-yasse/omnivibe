from django.http import HttpResponse
from django.urls import path
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes
from rest_framework.response import Response

from omni.vertical import VResource

from . import services as s
from .models import Fine, Hold, Item, ItemType, Loan, Patron, PatronCategory, Record
from .workflows import hold_flow, item_flow

M = "library"
REF = ["code", "name", "order", "is_active"]


def _checkout(item, actor, data):
    return s.checkout(item=item, patron=Patron.objects.get(pk=data["patron_id"], entity_id=item.entity_id),
                      actor=actor)


def _checkin(item, actor, data):
    return s.checkin(item=item, actor=actor)


R = [
    VResource(model=Record, endpoint=f"{M}/records", module=M, label="Notices", validate=s.validate_record,
              fields=["id", "entity_id", "format", "marc", "title", "author", "isbn", "publisher", "year", "subjects",
                      "language", "doc_type", "source_id", "published"],
              writable=["format", "marc", "doc_type", "published"], filters={"doc_type", "isbn", "format"}),
    VResource(model=ItemType, endpoint=f"{M}/item-types", module=M, label="Types d'exemplaire",
              fields=["id", "entity_id", *REF, "loanable", "loan_days"], writable=[*REF, "loanable", "loan_days"],
              filters={"is_active"}),
    VResource(model=Item, endpoint=f"{M}/items", module=M, label="Exemplaires", workflow=item_flow,
              fields=["id", "entity_id", "record_id", "barcode", "call_number", "item_type_id", "location", "price",
                      "acquired_on", "status"],
              writable=["record_id", "barcode", "call_number", "item_type_id", "location", "price", "acquired_on"],
              filters={"record_id", "barcode", "status", "location"},
              actions={"checkout": _checkout, "checkin": _checkin, "lost": s.declare_lost},
              action_perms=("circulate_item",)),
    VResource(model=PatronCategory, endpoint=f"{M}/patron-categories", module=M, label="Catégories de lecteurs",
              fields=["id", "entity_id", *REF, "max_loans", "max_renewals", "fine_per_day", "max_fines", "annual_fee"],
              writable=[*REF, "max_loans", "max_renewals", "fine_per_day", "max_fines", "annual_fee"],
              filters={"is_active"}),
    VResource(model=Patron, endpoint=f"{M}/patrons", module=M, label="Lecteurs",
              fields=["id", "entity_id", "contact_id", "card_number", "category_id", "expires_on", "blocked"],
              writable=["contact_id", "card_number", "category_id", "expires_on", "blocked"],
              filters={"card_number", "category_id"}),
    VResource(model=Loan, endpoint=f"{M}/loans", module=M, label="Prêts",
              fields=["id", "entity_id", "item_id", "patron_id", "issued_on", "due_on", "returned_on", "renewals",
                      "fine"], writable=[], filters={"patron_id", "item_id"}, actions={"renew": s.renew}),
    VResource(model=Hold, endpoint=f"{M}/holds", module=M, label="Réservations", workflow=hold_flow,
              validate=s.validate_hold,
              fields=["id", "entity_id", "record_id", "patron_id", "item_id", "ready_until", "status"],
              writable=["record_id", "patron_id"], filters={"record_id", "patron_id", "status"}),
    VResource(model=Fine, endpoint=f"{M}/fines", module=M, label="Amendes",
              fields=["id", "entity_id", "patron_id", "loan_id", "reason", "amount", "paid"],
              writable=["paid"], filters={"patron_id", "reason"}),
]


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
def import_view(request, entity_id: int):
    """POST MARCXML (body or file `file`), ?format=marc21|unimarc&dry_run=1"""
    data = request.FILES["file"].read() if "file" in request.FILES else request.body
    return Response(s.import_marcxml(entity_id=entity_id, data=data, fmt=request.GET.get("format", "marc21"),
                                     actor=request.user, dry_run=request.GET.get("dry_run") == "1"))


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
def export_view(request, entity_id: int):
    from omni.core.permissions import ensure_perm
    ensure_perm(request.user, f"{M}.view_record", entity_id=entity_id)
    return HttpResponse(s.export_marcxml(entity_id=entity_id), content_type="application/marcxml+xml")


urlpatterns = [u for r in R for u in r.urls()] + [
    path(f"{M}/opac/<int:entity_id>", s.opac_view),
    path(f"{M}/import/<int:entity_id>", import_view),
    path(f"{M}/export/<int:entity_id>", export_view),
]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/library)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "holds")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("library", "loans", "holds", "records", "patrons")
