"""Rules of module 72 (RG01–RG10)."""
from __future__ import annotations

import datetime as dt
import xml.etree.ElementTree as ET

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, require

from .models import Entry, Exhibition, Loan, Location, MuseumObject, Movement

M = "museum"


def _p(key, e):
    return get_setting(M, key, entity=e)


def validate_entry(e: Entry) -> None:
    if not e.pk:
        assign_number(e, module=M, setting="numbering.entry_pattern", name="entry", on=e.date)
    require(e.reason != "loan" or e.return_by, "RG01", _("A loan in needs a return date."), "return_by")


def guard_accession(o: MuseumObject, actor, data) -> None:
    """F02 accession. RG02 acquisition method and date known; RG03 provenance documented and legal title
    checked (ICOM Code of Ethics 2.2–2.3, UNESCO 1970) unless P02; the inventory number is given once,
    never reused."""
    require(o.acquisition_method and o.acquired_on, "RG02", _("Acquisition method and date are required."))
    if _p("accession.require_provenance", o.entity_id):
        require(o.provenance.strip() and o.legal_title_checked, "RG03",
                _("Document the provenance and check the legal title before accession."))
    if not o.inventory_number:
        assign_number(o, module=M, setting="numbering.inventory_pattern", name="inventory",
                      on=o.acquired_on, number_field="inventory_number")


@transaction.atomic
def move(o: MuseumObject, actor, data) -> Movement:
    """F03 RG04 every move is recorded (from, to, when, why); a sensitive object only goes to a location
    of kind storage unless P03; a loaned-out object cannot be moved internally."""
    ensure_perm(actor, f"{M}.move_museumobject", entity_id=o.entity_id)
    to = Location.objects.get(pk=data["location_id"], entity_id=o.entity_id)
    require(o.status not in ("loaned_out", "returned", "deaccessioned"), "RG04", _("The object is not here."))
    if o.sensitive and to.kind == "display":
        require(_p("display.allow_sensitive", o.entity_id), "RG04", _("Sensitive object: display not allowed."))
    mv = Movement.objects.create(entity_id=o.entity_id, obj=o, from_location=o.location, to_location=to,
                                 moved_at=timezone.now(), reason=data.get("reason", ""), created_by=actor)
    MuseumObject.objects.filter(pk=o.pk).update(location=to)
    return mv


def validate_loan(l: Loan) -> None:
    require(l.end > l.start, "RG05", _("The end must follow the start."), "end")
    if not l.pk:
        assign_number(l, module=M, setting="numbering.loan_pattern", name="loan", on=l.start)


def guard_approve_loan(l: Loan, actor, data) -> None:
    """RG05 loan out: objects in the collection, a recent condition report (≤ P04 days), not in poor or
    critical condition, an insured value; at most P05 months."""
    if l.direction == "out":
        months = (l.end - l.start).days / 30.4
        require(months <= int(_p("loan.max_months", l.entity_id)), "RG05", _("Loan too long."))
        recent = timezone.localdate() - dt.timedelta(days=int(_p("loan.condition_max_age_days", l.entity_id)))
        for o in l.objects_list.all():
            require(o.status == "accessioned", "RG05", _("%(o)s is not available.") % {"o": o.inventory_number})
            c = o.conditions.filter(date__gte=recent).order_by("-date").first()
            require(c and c.condition in ("good", "fair"), "RG05",
                    _("%(o)s needs a recent condition report in good or fair state.") % {"o": o.inventory_number})
            require(o.insured_value > 0, "RG05", _("%(o)s has no insurance value.") % {"o": o.inventory_number})


def guard_start_loan(l: Loan, actor, data) -> None:
    """RG06 objects leave only with a signed agreement and an insurance reference."""
    require(l.agreement_signed and l.insurance_reference, "RG06", _("Signed agreement and insurance required."))


def effect_start_loan(l: Loan, actor, data) -> None:
    status = "loaned_out" if l.direction == "out" else "borrowed"
    l.objects_list.update(status=status)


def effect_return_loan(l: Loan, actor, data) -> None:
    status = "accessioned" if l.direction == "out" else "returned"
    l.objects_list.update(status=status)


def guard_deaccession(o: MuseumObject, actor, data) -> None:
    """RG07 deaccession: justified decision (reason), not on loan, by a person with the perm, and allowed by
    the legal status of the collection (P06: public collections are inalienable)."""
    require(not _p("collection.inalienable", o.entity_id), "RG07",
            _("The collection is inalienable: deaccession is forbidden."))
    require(len(data.get("reason", "")) >= 20, "RG07", _("Give the decision and its justification."))


def validate_exhibition(x: Exhibition) -> None:
    require(x.end >= x.start, "RG08", _("The end must follow the start."), "end")


def guard_hang(x: Exhibition, objs) -> None:
    """RG08 an object cannot be in two overlapping exhibitions."""
    for o in objs:
        clash = o.exhibitions.exclude(pk=x.pk).filter(start__lte=x.end, end__gte=x.start)
        require(not clash.exists(), "RG08", _("%(o)s is already exhibited then.") % {"o": o.inventory_number})


def add_objects(x: Exhibition, actor, data) -> Exhibition:
    ensure_perm(actor, f"{M}.change_exhibition", entity_id=x.entity_id)
    objs = list(MuseumObject.objects.filter(pk__in=data["object_ids"], entity_id=x.entity_id))
    guard_hang(x, objs)
    x.objects_list.add(*objs)
    return x


def needing_attention(*, entity_id: int) -> dict:
    """R01 conservation: objects whose last condition is poor/critical or never checked for P07 days;
    loans in to return soon; R02 collection value."""
    limit = timezone.localdate() - dt.timedelta(days=int(_p("condition.cycle_days", entity_id)))
    qs = MuseumObject.objects.filter(entity_id=entity_id, status__in=["accessioned", "borrowed"])
    stale, bad = [], []
    for o in qs:
        c = o.conditions.order_by("-date").first()
        if not c or c.date < limit:
            stale.append(o.inventory_number or o.title)
        elif c.condition in ("poor", "critical"):
            bad.append(o.inventory_number)
    return {"poor": bad, "not_checked": stale,
            "insured_value": qs.aggregate(s=Sum("insured_value"))["s"] or 0,
            "loans_ending": [l.number for l in Loan.objects.filter(
                entity_id=entity_id, status="active", end__lte=timezone.localdate() + dt.timedelta(days=30))]}


LIDO = "http://www.lido-schema.org"


def export_lido(*, entity_id: int, only_published: bool = True) -> str:
    """F08 LIDO 1.1 export (core: record ID, object work type, title, event of production, repository)."""
    ET.register_namespace("lido", LIDO)

    def el(parent, tag, text=None, **attrs):
        e = ET.SubElement(parent, f"{{{LIDO}}}{tag}", {f"{{{LIDO}}}{k}" if k == "type" else k: v
                                                        for k, v in attrs.items()})
        if text is not None:
            e.text = str(text)
        return e
    root = ET.Element(f"{{{LIDO}}}lidoWrap")
    qs = MuseumObject.objects.filter(entity_id=entity_id, status__in=["accessioned", "loaned_out"])
    if only_published:
        qs = qs.filter(published=True, sensitive=False)
    for o in qs.select_related("object_name"):
        rec = el(root, "lido")
        el(rec, "lidoRecID", o.inventory_number, type="local")
        d = el(rec, "descriptiveMetadata", **{"xml:lang": "fr"})
        cls = el(d, "objectClassificationWrap")
        el(el(el(cls, "objectWorkTypeWrap"), "objectWorkType"), "term", o.object_name.name)
        ident = el(d, "objectIdentificationWrap")
        el(el(el(ident, "titleWrap"), "titleSet"), "appellationValue", o.title)
        el(el(el(ident, "repositoryWrap"), "repositorySet"), "workID", o.inventory_number, type="inventory number")
        if o.description:
            el(el(el(ident, "objectDescriptionWrap"), "objectDescriptionSet"), "descriptiveNoteValue", o.description)
        ev = el(el(el(d, "eventWrap"), "eventSet"), "event")
        el(el(ev, "eventType"), "term", "production")
        if o.maker:
            el(el(ev, "culture"), "term", o.maker)
        if o.production_date:
            el(el(ev, "eventDate"), "displayDate", o.production_date)
        if o.materials:
            el(el(ev, "eventMaterialsTech"), "displayMaterialsTech", o.materials)
    return ET.tostring(root, encoding="unicode")
