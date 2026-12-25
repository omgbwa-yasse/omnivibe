"""Rules of module 136 Historical archives (RG01–RG24, docs/02-fonctionnalites.md §2.4).

Workflows call the guards and effects below; API actions call the public functions with the signature
`fn(obj, actor, data)`. Public interface for add-ons (docs/03 §3.8): `register_fetcher`, `new_slip`,
`add_slip_line`, `store_file`, `read_file`."""

from __future__ import annotations

import datetime as dt
import hashlib
from collections.abc import Callable
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import has_perm
from omni.core.settings import get_setting
from omni.vertical import add_months, assign_number, emit, payload, require

from . import storage
from .models import (
    Accession,
    AccessRule,
    Carrier,
    Cart,
    CartEntry,
    Condition,
    Container,
    DescriptionLevel,
    DescriptionUnit,
    DigitalObject,
    EnvironmentReading,
    ExhibitionLoan,
    FileFormat,
    FixityCheck,
    MediumType,
    PreservationAction,
    Reader,
    ReadingRequest,
    ReproductionOrder,
    Shelf,
    TransferLine,
    TransferSlip,
    Treatment,
    Weeding,
)

M = "historical_archives"


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def _today() -> dt.date:
    return timezone.localdate()


def _years(d: dt.date, n: int) -> dt.date:
    return add_months(d, 12 * n)


# ── SD05 Description ──────────────────────────────────────────────────────────────────────────


def compute_open_on(u: DescriptionUnit) -> dt.date | None:
    """RG03 date the unit becomes open: own rule, else inherited from the parents, else default rule (P08)."""
    rule, node = u.access_rule, u
    while rule is None and node.parent_id:
        node = node.parent
        rule = node.access_rule
    if rule is None and (code := _p("access.default_rule", u.entity_id)):
        rule = AccessRule.objects.filter(entity_id=u.entity_id, code=code).first()
    if rule is None or rule.basis == AccessRule.Basis.NONE:
        return None
    start = u.reference_date if rule.basis in (AccessRule.Basis.BIRTH, AccessRule.Basis.DEATH) else (
        u.date_end or u.date_start)
    if start is None:   # no date known: closed until the archivist dates it
        return dt.date.max
    return _years(start, rule.delay_years)


def is_open(u: DescriptionUnit, on: dt.date | None = None) -> bool:
    return u.open_on is None or u.open_on <= (on or _today())


def validate_unit(u: DescriptionUnit) -> None:
    """RG01 hierarchy, RG02 dates, RG03 access date."""
    u.reference_code = u.reference_code.strip()
    require(bool(u.reference_code), "RG01", _("The reference code is required."), "reference_code")
    if u.parent_id:
        require(u.parent_id != u.pk, "RG01", _("A unit cannot be its own parent."), "parent")
        node = u.parent
        while node is not None:
            require(node.pk != u.pk, "RG01", _("This parent would create a loop."), "parent")
            node = node.parent
        require(u.level.rank > u.parent.level.rank, "RG01",
                _("A child unit must have a lower level than its parent (e.g. a file inside a series)."), "level")
    else:
        require(u.level.rank == 1 or not _p("description.root_is_fonds", u.entity_id), "RG01",
                _("A unit without parent must be a fonds (P10)."), "level")
    if u.date_start and u.date_end:
        require(u.date_start <= u.date_end, "RG02", _("The start date is after the end date."), "date_end")
    if u.parent_id and _p("description.dates_within_parent", u.entity_id):
        p = u.parent
        require(not (p.date_start and u.date_start and u.date_start < p.date_start), "RG02",
                _("The dates fall outside those of the parent unit."), "date_start")
        require(not (p.date_end and u.date_end and u.date_end > p.date_end), "RG02",
                _("The dates fall outside those of the parent unit."), "date_end")
    u.open_on = compute_open_on(u)


def guard_validate_unit(u: DescriptionUnit, actor, data) -> None:
    """RG04 the six mandatory ISAD(G) elements (3.1.1–3.1.5, 3.2.1 for fonds)."""
    require(bool(u.title and u.reference_code), "RG04", _("Reference code and title are required."))
    require(bool(u.date_text or u.date_start or u.date_end), "RG04", _("Give the dates of the unit (3.1.3)."))
    require(bool(u.extent) or u.level.rank > 2, "RG04", _("Give the extent and medium (3.1.5)."))
    require(u.creator_id is not None or u.parent_id is not None, "RG04", _("Give the name of the creator (3.2.1)."))


def guard_publish(u: DescriptionUnit, actor, data) -> None:
    """RG05 only open units, whose parent is published, go to the public catalogue."""
    validate_unit(u)
    require(not u.personal_data or is_open(u), "RG05",
            _("This unit contains personal data and is not yet open: it cannot be published."))
    if u.parent_id:
        require(u.parent.status == DescriptionUnit.Status.PUBLISHED, "RG05", _("Publish the parent unit first."))


def guard_withdraw(u: DescriptionUnit, actor, data) -> None:
    for child in u.children.filter(status=DescriptionUnit.Status.PUBLISHED):
        child.status, child.status_reason = DescriptionUnit.Status.WITHDRAWN, u.status_reason or ""
        child.save(update_fields=["status", "status_reason"])


def finding_aid(u: DescriptionUnit, actor=None, data=None) -> dict:
    """R01 finding aid: the tree under the unit, with extent and carriers."""
    def node(x: DescriptionUnit) -> dict:
        return {"reference_code": x.reference_code, "title": x.title, "level": x.level.name, "dates": x.date_text,
                "status": x.status, "open_on": x.open_on.isoformat() if x.open_on and x.open_on != dt.date.max
                else None, "carriers": x.carriers.count(), "files": x.digital_objects.count(),
                "children": [node(c) for c in x.children.select_related("level").order_by("order", "reference_code")]}
    return node(u)


def add_terms(u: DescriptionUnit, actor, data) -> dict:
    """S41 index a unit with thesaurus terms (codes separated by ;)."""
    from .models import IndexTerm, UnitIndex
    n = 0
    for code in [c.strip() for c in (data["terms"] or "").split(";") if c.strip()]:
        term = IndexTerm.objects.filter(entity_id=u.entity_id, code=code, is_active=True).first()
        require(term is not None, "RG06", _("Unknown term: %(c)s") % {"c": code}, "terms")
        n += UnitIndex.objects.get_or_create(entity_id=u.entity_id, unit=u, term=term)[1]
    return {"added": n}


# ── SD04 Accessions ───────────────────────────────────────────────────────────────────────────


def validate_accession(a: Accession) -> None:
    """RG07 a deposit has an end date; a purchase has a price."""
    if a.method == Accession.Method.DEPOSIT:
        require(a.deposit_until is not None, "RG07", _("A deposit has an end date."), "deposit_until")
    else:
        a.deposit_until = None
    if a.method == Accession.Method.PURCHASE:
        require(a.price > 0, "RG07", _("Give the purchase price."), "price")


def guard_process_accession(a: Accession, actor, data) -> None:
    """RG08 donations, deposits, purchases and bequests need a signed deed before processing (P13)."""
    if a.method != Accession.Method.TRANSFER and _p("accession.require_agreement", a.entity_id):
        require(a.agreement_signed, "RG08", _("The deed (agreement) must be signed before processing."))
    require(a.units.exists() or a.slips.exists(), "RG08", _("Describe at least one unit from this accession."))


# ── SD04 Transfer slips (versements) ─────────────────────────────────────────────────────────

FETCHERS: dict[str, Callable[[TransferLine], tuple[str, str, str, int]]] = {}


def register_fetcher(source: str, fn: Callable[[TransferLine], tuple[str, str, str, int]]) -> None:
    """Extension point: an add-on fetches the content of its lines → (provider, ref, sha256, size)."""
    FETCHERS[source] = fn


def new_slip(*, entity_id: int, service: str, source: str = "manual", actor=None, **fields) -> TransferSlip:
    slip = TransferSlip(entity_id=entity_id, service=service, source=source, proposed_on=_today(),
                        created_by=actor, **fields)
    assign_number(slip, module=M, setting="numbering.slip_pattern", name="slip")
    slip.save()
    return slip


def add_slip_line(slip: TransferSlip, **fields) -> TransferLine:
    require(slip.status == TransferSlip.Status.PROPOSED, "RG09", _("Lines can only be added to a proposed slip."))
    return TransferLine.objects.create(entity_id=slip.entity_id, slip=slip, **fields)


def validate_line(line: TransferLine) -> None:
    require(line.slip.status == TransferSlip.Status.PROPOSED, "RG09", _("The slip is no longer editable."))


def guard_receive_slip(slip: TransferSlip, actor, data) -> None:
    require(slip.lines.exists(), "RG09", _("A slip without lines cannot be received."))
    slip.received_by = actor


def effect_check_slip(slip: TransferSlip, actor, data) -> None:
    """RG10 every digital line is fetched and its SHA-256 recomputed; physical lines are ticked by data."""
    missing = {int(x) for x in (data.get("missing_lines") or [])}
    for line in slip.lines.all():
        if line.pk in missing:
            line.fixity = TransferLine.Check.MISSING
        elif line.expected_sha256 or line.source_document:
            try:
                if not line.storage_ref and (fetch := FETCHERS.get(slip.source)):
                    line.provider, line.storage_ref, line.received_sha256, line.size = fetch(line)
                elif line.storage_ref:
                    line.received_sha256 = hashlib.sha256(storage.read(slip.entity_id, line.provider,
                                                                       line.storage_ref)).hexdigest()
            except Exception:   # noqa: BLE001 — a file that cannot be read is reported as missing
                line.received_sha256 = ""
            line.fixity = (TransferLine.Check.MISSING if not line.received_sha256 else
                           TransferLine.Check.OK if line.received_sha256 == (line.expected_sha256
                                                                             or line.received_sha256)
                           else TransferLine.Check.MISMATCH)
        else:
            line.fixity = TransferLine.Check.OK
        line.save(update_fields=["fixity", "provider", "storage_ref", "received_sha256", "size"])
    slip.checked_by = actor


def guard_accept_slip(slip: TransferSlip, actor, data) -> None:
    """RG11 a slip with a missing line or a wrong checksum is refused unless P14 allows it."""
    bad = slip.lines.exclude(fixity=TransferLine.Check.OK).count()
    require(bad == 0 or _p("transfer.accept_with_anomalies", slip.entity_id), "RG11",
            _("%(n)s line(s) are missing or do not match their checksum.") % {"n": bad})
    slip.accepted_by = actor


def guard_integrate_slip(slip: TransferSlip, actor, data) -> None:
    require(slip.parent_unit_id is not None, "RG12", _("Choose the unit under which the transfer is integrated."))


def effect_integrate_slip(slip: TransferSlip, actor, data) -> None:
    """RG12 one unit per line under the chosen parent; carriers for boxes, digital objects for files;
    the accession is created when the slip has none."""
    eid = slip.entity_id
    parent = slip.parent_unit
    level_code = _p("transfer.unit_level", eid)
    level = (DescriptionLevel.objects.filter(entity_id=eid, code=level_code).first()
             or DescriptionLevel.objects.filter(entity_id=eid, rank__gt=parent.level.rank).order_by("rank").first())
    require(level is not None and level.rank > parent.level.rank, "RG12",
            _("No level of description below the parent unit (P15)."))
    if slip.accession_id is None:
        acc = Accession(entity_id=eid, method=Accession.Method.TRANSFER, date=_today(), title=slip.service,
                        creator=slip.creator, status=Accession.Status.RECEIVED, received_at=timezone.now(),
                        created_by=actor)
        assign_number(acc, module=M, setting="numbering.accession_pattern", name="accession")
        acc.save()
        slip.accession = acc
    paper = MediumType.objects.filter(entity_id=eid, code=_p("transfer.default_medium", eid)).first()
    file_medium = MediumType.objects.filter(entity_id=eid, family=MediumType.Family.BORN_DIGITAL).first()
    for i, line in enumerate(slip.lines.exclude(fixity=TransferLine.Check.MISSING).order_by("id"), 1):
        u = DescriptionUnit(entity_id=eid, parent=parent, level=level, title=line.title,
                            reference_code=f"{parent.reference_code}/{slip.number}-{i}", date_text=line.date_range,
                            date_end=line.date_end, creator=slip.creator or parent.creator,
                            accession=slip.accession, archival_history=_("Transfer slip %(n)s from %(s)s")
                            % {"n": slip.number, "s": slip.service}, description_date=_today(), created_by=actor)
        validate_unit(u)
        u.save()
        if line.storage_ref:
            DigitalObject.objects.create(entity_id=eid, unit=u, origin=DigitalObject.Origin.TRANSFER,
                                         filename=line.filename or line.title, mime_type=line.mime_type,
                                         file_format=guess_format(eid, line.mime_type, line.filename),
                                         size=line.size or 0, sha256=line.received_sha256,
                                         provider=line.provider, storage_ref=line.storage_ref,
                                         fixity_checked_at=timezone.now(), fixity_ok=True, created_by=actor)
        medium = line.medium_type or (file_medium if line.storage_ref else paper)
        if medium is not None and (not line.storage_ref or line.medium_type):
            Carrier.objects.create(entity_id=eid, unit=u, medium_type=medium, quantity=line.quantity,
                                   label=line.box_ref, extraction=_extraction_for(medium), created_by=actor)
        line.unit = u
        line.save(update_fields=["unit"])
    slip.integrated_by = actor


# ── SD03 Stores and containers ────────────────────────────────────────────────────────────────


def shelf_occupancy(shelf: Shelf) -> dict:
    used = sum((c.container_type.linear_m for c in shelf.containers.filter(archived_at__isnull=True)
                .select_related("container_type")), Decimal("0"))
    rate = (used / shelf.length_m * 100) if shelf.length_m else Decimal("0")
    return {"shelf": shelf.code, "length_m": shelf.length_m, "used_m": used, "free_m": shelf.length_m - used,
            "rate": round(rate, 1)}


def validate_container(c: Container) -> None:
    """RG13 a container does not overflow its shelf (P11)."""
    c.code = c.code.strip().upper()
    if c.shelf_id and c.shelf.length_m and _p("storage.block_when_full", c.entity_id):
        others = sum((x.container_type.linear_m for x in c.shelf.containers.exclude(pk=c.pk)
                      .filter(archived_at__isnull=True).select_related("container_type")), Decimal("0"))
        require(others + c.container_type.linear_m <= c.shelf.length_m, "RG13",
                _("The shelf is full: %(free)s m left.") % {"free": c.shelf.length_m - others}, "shelf")


def move_container(c: Container, actor, data) -> Container:
    """F09 move a container to another shelf and position (code-barre scanné)."""
    c.shelf = Shelf.objects.get(pk=data["shelf_id"], entity_id=c.entity_id)
    c.bay, c.level, c.position = data.get("bay"), data.get("level"), data.get("position")
    validate_container(c)
    c.updated_by = actor
    c.save()
    return c


def occupancy(shelf: Shelf, actor=None, data=None) -> dict:
    """R03 occupancy of a shelf."""
    return shelf_occupancy(shelf)


def validate_reading(r: EnvironmentReading) -> None:
    """RG14 a reading out of the room's targets ± tolerance (P16, P17) is flagged and alerts the keeper."""
    room = r.room
    tol_t = Decimal(str(_p("environment.temperature_tolerance", r.entity_id)))
    tol_h = int(_p("environment.humidity_tolerance", r.entity_id))
    out = False
    if room.temperature_target is not None:
        out |= abs(Decimal(r.temperature) - room.temperature_target) > tol_t
    if room.humidity_target is not None:
        out |= abs(int(r.humidity) - room.humidity_target) > tol_h
    if out and not r.out_of_range:
        emit("historical_archives.environment.alert", {"id": None, "entity_id": r.entity_id, "room": room.code,
                                                        "temperature": str(r.temperature), "humidity": r.humidity})
    r.out_of_range = out


# ── SD06 Carriers, digital objects, preservation ──────────────────────────────────────────────


def _extraction_for(medium: MediumType) -> str:
    return Carrier.Extraction.TO_DO if medium.holds_data else Carrier.Extraction.NOT_APPLICABLE


def validate_carrier(c: Carrier) -> None:
    """RG15 a carrier that holds data (CD, tape, floppy…) is put on the extraction list."""
    if c.pk is None or c.extraction in ("", Carrier.Extraction.NOT_APPLICABLE):
        c.extraction = _extraction_for(c.medium_type)
    if c.made_year:
        require(1000 <= c.made_year <= _today().year, "RG15", _("Implausible year."), "made_year")


def risk_reasons(c: Carrier, on: dt.date | None = None) -> list[str]:
    """RG16 why a carrier is at risk: lifespan nearly reached, no playback equipment, obsolete, condition."""
    on = on or _today()
    t, out = c.medium_type, []
    pending = c.extraction in (Carrier.Extraction.TO_DO, Carrier.Extraction.FAILED)
    if t.lifespan_years and c.made_year:
        horizon = int(_p("risk.horizon_years", c.entity_id))
        if c.made_year + t.lifespan_years - horizon <= on.year:
            out.append("lifespan")
    if pending and not t.reader_available:
        out.append("no_reader")
    if pending and t.obsolescence_risk == MediumType.Risk.HIGH:
        out.append("obsolete")
    if c.condition in (Condition.POOR, Condition.CRITICAL):
        out.append("condition")
    if c.extraction == Carrier.Extraction.UNREADABLE:
        out.append("unreadable")
    return out


def carriers_at_risk(entity_id: int) -> list[dict]:
    """R02 carriers at risk, worst first."""
    rows = []
    for c in Carrier.objects.filter(entity_id=entity_id, archived_at__isnull=True).select_related("medium_type",
                                                                                                  "unit"):
        if reasons := risk_reasons(c):
            rows.append({"carrier": c.pk, "unit": c.unit.reference_code, "type": c.medium_type.name,
                         "label": c.label, "reasons": reasons})
    return sorted(rows, key=lambda r: -len(r["reasons"]))


def guess_format(entity_id: int, mime: str, filename: str) -> FileFormat | None:
    ext = (filename or "").rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    qs = FileFormat.objects.filter(entity_id=entity_id, is_active=True)
    if mime and (f := qs.filter(mime_type=mime).first()):
        return f
    for f in qs.exclude(extensions=""):
        if ext and ext in [e.strip().lower().lstrip(".") for e in f.extensions.split(",")]:
            return f
    return None


def add_digital_object(*, unit: DescriptionUnit, filename: str, content: bytes, mime_type: str, actor,
                       origin: str = DigitalObject.Origin.BORN_DIGITAL, carrier: Carrier | None = None,
                       derived_from: DigitalObject | None = None) -> DigitalObject:
    """F12 store a file (T12): size limit (P18), SHA-256, format identified, carrier marked extracted."""
    max_mb = int(_p("upload.max_mb", unit.entity_id))
    require(len(content) <= max_mb * 1024 * 1024, "RG17", _("The file exceeds %(n)s MB.") % {"n": max_mb}, "file")
    require(bool(content), "RG17", _("The file is empty."), "file")
    sha = hashlib.sha256(content).hexdigest()
    provider, ref = storage.save(unit.entity_id, f"historical_archives/{unit.entity_id}/{unit.pk}/{sha}",
                                 content, mime_type)
    obj = DigitalObject.objects.create(
        entity_id=unit.entity_id, unit=unit, carrier=carrier, derived_from=derived_from, origin=origin,
        filename=filename[:255], mime_type=mime_type or "", file_format=guess_format(unit.entity_id, mime_type,
                                                                                     filename),
        size=len(content), sha256=sha, provider=provider, storage_ref=ref, fixity_checked_at=timezone.now(),
        fixity_ok=True, created_by=actor)
    if carrier is not None:
        carrier.extraction, carrier.extracted_at = Carrier.Extraction.DONE, timezone.now()
        carrier.save(update_fields=["extraction", "extracted_at"])
        emit("historical_archives.carrier.extracted", payload(carrier, actor, digital_object=obj.pk))
    return obj


def extraction_failed(c: Carrier, actor, data) -> Carrier:
    """F11 record a failed extraction attempt; `final` marks the carrier unreadable."""
    require(c.extraction in (Carrier.Extraction.TO_DO, Carrier.Extraction.FAILED), "RG15",
            _("This carrier has nothing to extract."))
    c.extraction = Carrier.Extraction.UNREADABLE if data.get("final") else Carrier.Extraction.FAILED
    c.save(update_fields=["extraction"])
    return c


def verify_fixity(o: DigitalObject, actor=None, data=None) -> FixityCheck:
    """RG18 recompute the SHA-256 of a stored file; a difference raises an alert."""
    try:
        found = hashlib.sha256(storage.read(o.entity_id, o.provider, o.storage_ref)).hexdigest()
        msg = ""
    except Exception as e:   # noqa: BLE001 — unreadable storage is a failed check
        found, msg = "", str(e)[:255]
    ok = found == o.sha256
    o.fixity_checked_at, o.fixity_ok = timezone.now(), ok
    o.save(update_fields=["fixity_checked_at", "fixity_ok"])
    check = FixityCheck.objects.create(entity_id=o.entity_id, digital_object=o, checked_at=o.fixity_checked_at,
                                       ok=ok, found_sha256=found, message=msg)
    if not ok:
        emit("historical_archives.fixity.failed", payload(o, actor, filename=o.filename))
    return check


def validate_preservation(a: PreservationAction) -> None:
    require(bool(a.source_id) != bool(a.carrier_id), "RG19", _("Choose either a source file or a carrier."))


def guard_complete_preservation(a: PreservationAction, actor, data) -> None:
    """RG19 the result is recorded as a new digital object derived from the source."""
    require(bool(data.get("result_id")), "RG19", _("Upload the resulting file first, then give its id."))
    res = DigitalObject.objects.get(pk=data["result_id"], entity_id=a.entity_id)
    unit = a.source.unit if a.source_id else a.carrier.unit
    require(res.unit_id == unit.pk, "RG19", _("The resulting file must belong to the same unit."))
    res.origin, res.derived_from = DigitalObject.Origin.MIGRATION, a.source
    res.save(update_fields=["origin", "derived_from"])
    a.result, a.done_at = res, timezone.now()
    if a.carrier_id:
        a.carrier.extraction, a.carrier.extracted_at = Carrier.Extraction.DONE, timezone.now()
        a.carrier.save(update_fields=["extraction", "extracted_at"])


# ── SD07 Conservation ─────────────────────────────────────────────────────────────────────────


def validate_report(r) -> None:
    """RG20 a critical condition is urgent; the carrier takes the reported condition."""
    if r.condition == Condition.CRITICAL:
        r.priority = r.Priority.URGENT
    Carrier.objects.filter(pk=r.carrier_id).update(condition=r.condition)


def effect_start_treatment(t: Treatment, actor, data) -> None:
    require(t.carrier.location_status == Carrier.Location.IN_PLACE, "RG21", _("The carrier is not in place."))
    t.start = t.start or _today()
    Carrier.objects.filter(pk=t.carrier_id).update(location_status=Carrier.Location.WORKSHOP)


def effect_finish_treatment(t: Treatment, actor, data) -> None:
    t.end = t.end or _today()
    upd = {"location_status": Carrier.Location.IN_PLACE}
    if t.condition_after:
        upd["condition"] = t.condition_after
    Carrier.objects.filter(pk=t.carrier_id).update(**upd)


# ── SD08 Reading room ─────────────────────────────────────────────────────────────────────────


def validate_reader(r: Reader) -> None:
    if not r.valid_until:
        r.valid_until = add_months(_today(), int(_p("reader.validity_months", r.entity_id)))
    if r.pk is None and not r.card_number:
        assign_number(r, module=M, setting="numbering.reader_pattern", name="reader", number_field="card_number")


def validate_request(q: ReadingRequest) -> None:
    """RG22 an active, valid reader who accepted the rules, within the daily limit of the category."""
    r = q.reader
    require(r.status == Reader.Status.ACTIVE, "RG22", _("The reader card is suspended."), "reader")
    require(r.valid_until >= _today(), "RG22", _("The reader card has expired."), "reader")
    require(r.rules_accepted, "RG22", _("The reader has not accepted the reading room rules."), "reader")
    if q.carrier_id:
        require(q.carrier.unit_id == q.unit_id, "RG22", _("This carrier belongs to another unit."), "carrier")
    if q.pk is None:
        n = ReadingRequest.objects.filter(reader=r, wanted_on=q.wanted_on).exclude(
            status__in=("refused", "cancelled")).count()
        require(n < r.category.daily_limit, "RG22",
                _("Daily limit reached (%(n)s requests).") % {"n": r.category.daily_limit}, "wanted_on")


def guard_approve_request(q: ReadingRequest, actor, data) -> None:
    """RG23 access period (or traced derogation), withdrawn units, fragile originals → surrogate."""
    u = q.unit
    require(u.status != DescriptionUnit.Status.WITHDRAWN, "RG23", _("This unit is withdrawn from access."))
    if not is_open(u, q.wanted_on):
        require(q.derogation and bool(q.derogation_ref.strip()), "RG23",
                _("Not open before %(d)s: a derogation with its reference is needed.")
                % {"d": u.open_on.isoformat() if u.open_on != dt.date.max else "?"})
        require(has_perm(actor, f"{M}.derogate_readingrequest", entity_id=q.entity_id), "RG23",
                _("You may not grant a derogation."))
    if q.carrier_id:
        c = q.carrier
        require(c.location_status == Carrier.Location.IN_PLACE, "RG23", _("The carrier is not in place."))
        if c.condition == Condition.CRITICAL and _p("reading.protect_fragile", q.entity_id):
            require(u.digital_objects.exists(), "RG23",
                    _("The original is too fragile and no copy exists: digitize or extract it first."))
            q.surrogate_only = True
    q.approved_by = actor


def effect_deliver(q: ReadingRequest, actor, data) -> None:
    q.delivered_at = timezone.now()
    q.due_back = q.delivered_at + dt.timedelta(hours=int(_p("reading.hours", q.entity_id)))
    if q.carrier_id and not q.surrogate_only:
        Carrier.objects.filter(pk=q.carrier_id).update(location_status=Carrier.Location.READING)
    if q.surrogate_only:
        DigitalObject.objects.filter(unit=q.unit).update(views=F("views") + 1)


def effect_return(q: ReadingRequest, actor, data) -> None:
    q.returned_at = timezone.now()
    if q.carrier_id and not q.surrogate_only:
        Carrier.objects.filter(pk=q.carrier_id).update(location_status=Carrier.Location.IN_PLACE)


def validate_reproduction(o: ReproductionOrder) -> None:
    """RG24 reproduction allowed for the category, of an open unit; price = pages × unit price."""
    require(o.reader.category.may_reproduce, "RG24", _("This reader category may not order reproductions."),
            "reader")
    require(is_open(o.unit), "RG24", _("The unit is not open: it cannot be reproduced."), "unit")
    o.amount = o.reproduction_type.unit_price * o.pages


# ── SD09 Exhibition loans ─────────────────────────────────────────────────────────────────────


def validate_loan(loan: ExhibitionLoan) -> None:
    require(loan.start <= loan.end, "RG25", _("The loan ends before it starts."), "end")
    max_months = int(_p("loan.max_months", loan.entity_id))
    require(loan.end <= add_months(loan.start, max_months), "RG25",
            _("A loan lasts at most %(n)s months.") % {"n": max_months}, "end")


def validate_loan_item(item) -> None:
    require(item.loan.status == ExhibitionLoan.Status.REQUESTED, "RG25", _("The loan is no longer editable."))
    require(item.carrier.condition != Condition.CRITICAL, "RG25", _("A carrier in critical condition is not lent."),
            "carrier")


def guard_send_loan(loan: ExhibitionLoan, actor, data) -> None:
    require(loan.agreement_signed, "RG25", _("The loan agreement must be signed."))
    require(loan.insured_value > 0, "RG25", _("Give the insured value."))
    items = list(loan.items.select_related("carrier"))
    require(bool(items), "RG25", _("Add the carriers lent."))
    for it in items:
        require(it.carrier.location_status == Carrier.Location.IN_PLACE, "RG25",
                _("Carrier %(c)s is not in place.") % {"c": it.carrier.label or it.carrier.pk})
        it.condition_out = it.condition_out or it.carrier.condition
        it.save(update_fields=["condition_out"])
    Carrier.objects.filter(pk__in=[i.carrier_id for i in items]).update(location_status=Carrier.Location.LOAN)


def effect_return_loan(loan: ExhibitionLoan, actor, data) -> None:
    for it in loan.items.select_related("carrier"):
        it.condition_back = it.condition_back or it.condition_out or it.carrier.condition
        it.save(update_fields=["condition_back"])
        Carrier.objects.filter(pk=it.carrier_id).update(location_status=Carrier.Location.IN_PLACE,
                                                        condition=it.condition_back)


# ── SD10 Carts and weeding ────────────────────────────────────────────────────────────────────


def cart_add(cart: Cart, actor, data) -> dict:
    """F20 add units, carriers or containers (ids separated by ,)."""
    def ids(key):
        return [int(x) for x in str(data.get(key) or "").replace(";", ",").split(",") if x.strip()]
    n = 0
    for key, model, field in (("unit_ids", DescriptionUnit, "unit"), ("carrier_ids", Carrier, "carrier"),
                              ("container_ids", Container, "container")):
        for obj in model.objects.filter(pk__in=ids(key), entity_id=cart.entity_id):
            n += CartEntry.objects.get_or_create(entity_id=cart.entity_id, cart=cart, **{field: obj})[1]
    return {"added": n, "total": cart.entries.count()}


def cart_move(cart: Cart, actor, data) -> dict:
    """F20 move every container of the cart to one shelf (capacity checked one by one)."""
    moved = 0
    for e in cart.entries.filter(container__isnull=False).select_related("container"):
        move_container(e.container, actor, {"shelf_id": data["shelf_id"]})
        moved += 1
    return {"moved": moved}


def cart_clear(cart: Cart, actor, data=None) -> dict:
    n, _d = cart.entries.all().delete()
    return {"removed": n}


def guard_approve_weeding(w: Weeding, actor, data) -> None:
    """RG26 no destruction without a visa (P19)."""
    if _p("weeding.visa_required", w.entity_id):
        require(bool(w.visa_authority.strip() and w.visa_reference.strip()), "RG26",
                _("Give the visa authority and reference."))


# ── Reports and daily task ────────────────────────────────────────────────────────────────────


def accession_register(entity_id: int, year: int) -> list[dict]:
    """R05 accession register of a year."""
    return [{"number": a.number, "date": a.date.isoformat(), "method": a.method, "title": a.title,
             "linear_m": str(a.extent_linear_m), "items": a.extent_items, "status": a.status}
            for a in Accession.objects.filter(entity_id=entity_id, date__year=year).order_by("date", "number")]


def reading_room_stats(entity_id: int, year: int) -> dict:
    """R04 reading room activity of a year."""
    qs = ReadingRequest.objects.filter(entity_id=entity_id, wanted_on__year=year)
    return {"requests": qs.count(), "delivered": qs.filter(status__in=("delivered", "returned")).count(),
            "refused": qs.filter(status="refused").count(), "derogations": qs.filter(derogation=True).count(),
            "readers": qs.values("reader").distinct().count(),
            "by_category": list(qs.values("reader__category__name").annotate(n=Count("id")).order_by("-n"))}


def holdings(entity_id: int) -> dict:
    """R06 holdings: linear metres, carriers by family, digital volume."""
    carriers = (Carrier.objects.filter(entity_id=entity_id, archived_at__isnull=True)
                .values("medium_type__family").annotate(n=Sum("quantity")).order_by("medium_type__family"))
    return {"linear_m": Accession.objects.filter(entity_id=entity_id, status="processed")
            .aggregate(s=Sum("extent_linear_m"))["s"] or Decimal("0"),
            "carriers": {r["medium_type__family"]: r["n"] for r in carriers},
            "digital_bytes": DigitalObject.objects.filter(entity_id=entity_id).aggregate(s=Sum("size"))["s"] or 0}


def daily(*, entity_id: int) -> dict:
    """Daily task: fixity checks due (P20), overdue reading room returns, deposits ending (P21)."""
    from django.db.models import Q
    interval = int(_p("fixity.interval_days", entity_id))
    limit = timezone.now() - dt.timedelta(days=interval)
    checked = 0
    for o in DigitalObject.objects.filter(entity_id=entity_id).filter(
            Q(fixity_checked_at__isnull=True) | Q(fixity_checked_at__lt=limit))[:500]:
        verify_fixity(o)
        checked += 1
    overdue = ReadingRequest.objects.filter(entity_id=entity_id, status="delivered", due_back__lt=timezone.now())
    for q in overdue:
        emit("historical_archives.reading.overdue", payload(q))
    soon = _today() + dt.timedelta(days=int(_p("deposit.notice_days", entity_id)))
    deposits = Accession.objects.filter(entity_id=entity_id, method="deposit", deposit_until__lte=soon,
                                        deposit_until__gte=_today())
    for a in deposits:
        emit("historical_archives.deposit.ending", payload(a))
    return {"fixity_checked": checked, "overdue": overdue.count(), "deposits_ending": deposits.count()}
