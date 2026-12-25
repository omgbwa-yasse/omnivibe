"""Rules of the portal add-on (RG40–RG52, docs/02-fonctionnalites.md).

Exposure rule (RG40), applied in every query, never only at display: a unit is visible when it is published and
open to access (open date reached or none) and every ancestor is published. Derogation requests are the only
exception: they may target a published unit that is not yet open; its content is never served."""

from __future__ import annotations

import datetime as dt
import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.historical_archives import services as ha
from modules.historical_archives import storage
from modules.historical_archives.models import (
    DescriptionUnit,
    DigitalObject,
    IndexTerm,
    Reader,
    ReaderCategory,
    ReadingRequest,
    ReproductionOrder,
    ReproductionType,
    UnitIndex,
)
from omni.core.settings import get_setting
from omni.vertical import assign_number, emit, payload, require

from .models import FeaturedUnit, NewsItem, PortalAccount, PortalPage, PortalRequest, SearchLog

M = "historical_archives"   # the add-on's parameters extend its parent's (P40–P49)
PAGE_SIZE = 20
ISAD = ["reference_code", "title", "date_text", "extent", "admin_history", "archival_history", "scope_content",
        "appraisal", "accruals", "arrangement", "access_note", "reproduction_conditions", "language",
        "physical_characteristics", "finding_aids", "originals_location", "copies_location", "related_units",
        "publication_note", "note"]


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def enabled(entity_id: int) -> bool:
    return bool(_p("portal.enabled", entity_id))


# ── RG40 exposure ─────────────────────────────────────────────────────────────────────────────


def _open_q() -> Q:
    return Q(open_on__isnull=True) | Q(open_on__lte=timezone.localdate())


def published(entity_id: int):
    return DescriptionUnit.objects.filter(entity_id=entity_id, status="published", archived_at__isnull=True)


def visible(entity_id: int):
    """RG40 published, open, and (checked per unit in `is_visible`) whose ancestors are published."""
    return published(entity_id).filter(_open_q())


def is_visible(u: DescriptionUnit) -> bool:
    if u.status != "published" or u.archived_at or not ha.is_open(u):
        return False
    node = u.parent
    while node is not None:
        if node.status != "published":
            return False
        node = node.parent
    return True


# ── Public catalogue ──────────────────────────────────────────────────────────────────────────


def _card(u: DescriptionUnit) -> dict:
    return {"id": u.pk, "reference_code": u.reference_code, "title": u.title, "dates": u.date_text,
            "level": u.level.name, "creator": u.creator.name if u.creator_id else "",
            "has_files": u.digital_objects.exists(), "summary": (u.scope_content or "")[:300]}


def home(entity_id: int) -> dict:
    from omni.core.models import Entity
    e = Entity.objects.get(pk=entity_id)
    featured = [dict(_card(f.unit), caption=f.caption)
                for f in FeaturedUnit.objects.filter(entity_id=entity_id, archived_at__isnull=True)
                .select_related("unit__level", "unit__creator") if is_visible(f.unit)]
    fonds = [_card(u) for u in visible(entity_id).filter(parent__isnull=True).select_related("level", "creator")]
    return {"institution": e.name, "title": _p("portal.title", entity_id) or e.name,
            "intro": _p("portal.intro", entity_id), "hours": _p("portal.hours", entity_id),
            "allow_download": bool(_p("portal.allow_download", entity_id)),
            "pages": [{"slug": p.slug, "title": p.title}
                      for p in PortalPage.objects.filter(entity_id=entity_id, published=True, archived_at=None)],
            "news": [{"title": n.title, "body": n.body, "date": n.published_on.isoformat()}
                     for n in NewsItem.objects.filter(entity_id=entity_id, published=True, archived_at=None,
                                                      published_on__lte=timezone.localdate())[:5]],
            "featured": featured, "fonds": fonds}


def page(entity_id: int, slug: str) -> dict | None:
    p = PortalPage.objects.filter(entity_id=entity_id, slug=slug, published=True, archived_at=None).first()
    return {"slug": p.slug, "title": p.title, "body": p.body} if p else None


def search(entity_id: int, params: dict) -> dict:
    """RG41 full-text search on visible units: code, title, contents, history, creator, index terms."""
    q = (params.get("q") or "").strip()[:200]
    qs = visible(entity_id).select_related("level", "creator")
    if q:
        terms = UnitIndex.objects.filter(entity_id=entity_id, term__name__icontains=q).values("unit_id")
        qs = qs.filter(Q(reference_code__icontains=q) | Q(title__icontains=q) | Q(scope_content__icontains=q)
                       | Q(admin_history__icontains=q) | Q(creator__name__icontains=q) | Q(pk__in=terms))
    filters = {}
    if f := params.get("fonds"):
        root = visible(entity_id).filter(pk=int(f)).first()
        ids, frontier = set(), [root.pk] if root else []
        while frontier:
            ids.update(frontier)
            frontier = list(DescriptionUnit.objects.filter(parent_id__in=frontier).values_list("pk", flat=True))
        qs, filters["fonds"] = qs.filter(pk__in=ids), int(f)
    if lvl := params.get("level"):
        qs, filters["level"] = qs.filter(level__code=lvl), lvl
    if c := params.get("creator"):
        qs, filters["creator"] = qs.filter(creator_id=int(c)), int(c)
    if t := params.get("term"):
        qs, filters["term"] = qs.filter(index_entries__term__code=t), t
    if fam := params.get("medium"):
        qs, filters["medium"] = qs.filter(carriers__medium_type__family=fam).distinct(), fam
    if params.get("files") in ("1", "true"):
        qs, filters["files"] = qs.filter(digital_objects__isnull=False).distinct(), True
    if y := params.get("from"):
        qs, filters["from"] = qs.exclude(date_end__year__lt=int(y)), int(y)
    if y := params.get("to"):
        qs, filters["to"] = qs.exclude(date_start__year__gt=int(y)), int(y)
    rows = [u for u in qs.order_by("reference_code")[:2000] if is_visible(u)]
    page_no = max(1, int(params.get("page") or 1))
    if q or filters:
        SearchLog.objects.create(entity_id=entity_id, query=q, filters=filters, results=len(rows))
    return {"count": len(rows), "page": page_no, "page_size": PAGE_SIZE,
            "results": [_card(u) for u in rows[(page_no - 1) * PAGE_SIZE: page_no * PAGE_SIZE]]}


def facets(entity_id: int) -> dict:
    from modules.historical_archives.models import Creator, DescriptionLevel, MediumType
    vis = visible(entity_id)
    return {"levels": [{"code": lv.code, "name": lv.name} for lv in DescriptionLevel.objects.filter(
                entity_id=entity_id, is_active=True)],
            "creators": [{"id": c.pk, "name": c.name} for c in Creator.objects.filter(
                entity_id=entity_id, units__in=vis).distinct()],
            "terms": [{"code": t.code, "name": t.name, "kind": t.kind} for t in IndexTerm.objects.filter(
                entity_id=entity_id, is_active=True, pk__in=UnitIndex.objects.filter(unit__in=vis)
                .values("term_id"))],
            "media": [{"code": c, "name": str(n)} for c, n in MediumType.Family.choices]}


def unit_detail(entity_id: int, pk: int) -> dict | None:
    """RG40 a hidden unit answers as if it did not exist (no information leak)."""
    u = DescriptionUnit.objects.select_related("level", "creator", "parent").filter(
        entity_id=entity_id, pk=pk).first()
    if u is None or not is_visible(u):
        return None
    crumbs, node = [], u.parent
    while node is not None:
        crumbs.insert(0, {"id": node.pk, "reference_code": node.reference_code, "title": node.title})
        node = node.parent
    files = [{"id": o.pk, "filename": o.filename, "mime_type": o.mime_type, "size": o.size}
             for o in _served_files(u)]
    return {**{f: getattr(u, f) for f in ISAD}, "id": u.pk, "level": u.level.name,
            "creator": {"id": u.creator_id, "name": u.creator.name, "history": u.creator.history,
                        "dates": u.creator.dates_of_existence} if u.creator_id else None,
            "breadcrumb": crumbs,
            "children": [_card(c) for c in u.children.select_related("level", "creator").order_by(
                "order", "reference_code") if is_visible(c)],
            "terms": [{"code": e.term.code, "name": e.term.name, "kind": e.term.kind}
                      for e in u.index_entries.select_related("term")],
            "carriers": [{"type": c.medium_type.name, "quantity": c.quantity, "label": c.label}
                         for c in u.carriers.select_related("medium_type")],
            "files": files, "allow_download": bool(_p("portal.allow_download", entity_id)),
            "can_request": True}


def _served_files(u: DescriptionUnit):
    """RG42 access copies when they exist, else the masters (never a file of a hidden unit)."""
    qs = u.digital_objects.filter(archived_at__isnull=True)
    return qs.filter(role="access") if qs.filter(role="access").exists() else qs


def file_for(entity_id: int, pk: int) -> tuple[DigitalObject, bytes] | None:
    o = DigitalObject.objects.select_related("unit").filter(entity_id=entity_id, pk=pk).first()
    if o is None or not is_visible(o.unit) or o not in _served_files(o.unit):
        return None
    data = storage.read(entity_id, o.provider, o.storage_ref)
    DigitalObject.objects.filter(pk=o.pk).update(views=o.views + 1)
    return o, data


# ── Reader accounts (RG43–RG47) ───────────────────────────────────────────────────────────────


def register(entity_id: int, data: dict) -> PortalAccount:
    """RG43 email unique per institution, password of at least P47 characters, rules accepted."""
    email = (data.get("email") or "").strip().lower()
    require("@" in email, "RG43", _("Give a valid email address."), "email")
    require(not PortalAccount.objects.filter(entity_id=entity_id, email=email).exists(), "RG43",
            _("An account already exists with this email."), "email")
    pw = data.get("password") or ""
    min_len = int(_p("portal.password_min", entity_id))
    require(len(pw) >= min_len, "RG43", _("The password needs at least %(n)s characters.") % {"n": min_len},
            "password")
    require(bool(data.get("rules_accepted")), "RG43", _("Accept the reading room rules."), "rules_accepted")
    name = (data.get("full_name") or "").strip()
    require(bool(name), "RG43", _("Give your full name."), "full_name")
    cat = ReaderCategory.objects.filter(entity_id=entity_id, code=data.get("category") or "researcher",
                                        is_active=True).first()
    require(cat is not None, "RG43", _("Unknown reader category."), "category")
    acc = PortalAccount.objects.create(entity_id=entity_id, email=email, full_name=name[:150],
                                       phone=(data.get("phone") or "")[:40], category=cat,
                                       research_topic=(data.get("research_topic") or "")[:255],
                                       rules_accepted=True, password_hash=make_password(pw))
    emit("historical_archives_portal.account.registered", payload(acc))
    return acc


def login(entity_id: int, email: str, password: str) -> PortalAccount:
    """RG44 token valid P46 days; rejected and closed accounts cannot sign in."""
    acc = PortalAccount.objects.filter(entity_id=entity_id, email=(email or "").strip().lower()).first()
    ok = acc is not None and check_password(password or "", acc.password_hash)
    require(ok, "RG44", _("Wrong email or password."))
    require(acc.status not in PortalAccount.FINAL, "RG44", _("This account is closed."))
    acc.token = secrets.token_hex(32)
    acc.token_expires = timezone.now() + dt.timedelta(days=int(_p("portal.token_days", entity_id)))
    acc.last_login = timezone.now()
    acc.save(update_fields=["token", "token_expires", "last_login"])
    return acc


def from_token(entity_id: int, token: str) -> PortalAccount | None:
    if not token:
        return None
    return PortalAccount.objects.filter(entity_id=entity_id, token=token, token_expires__gt=timezone.now()).exclude(
        status__in=PortalAccount.FINAL).select_related("reader").first()


def logout(acc: PortalAccount) -> None:
    acc.token, acc.token_expires = "", None
    acc.save(update_fields=["token", "token_expires"])


def me(acc: PortalAccount) -> dict:
    return {"full_name": acc.full_name, "email": acc.email, "status": acc.status,
            "status_label": str(acc.get_status_display()), "card_number": acc.reader.card_number if acc.reader_id
            else "", "valid_until": acc.reader.valid_until.isoformat() if acc.reader_id else None,
            "requests": [{"id": r.pk, "kind": r.kind, "kind_label": str(r.get_kind_display()), "unit": r.unit.title,
                          "reference_code": r.unit.reference_code, "wanted_on": r.wanted_on.isoformat()
                          if r.wanted_on else None, "status": r.status, "status_label": str(r.get_status_display()),
                          "reason": r.status_reason,
                          "number": (r.reading_request.number if r.reading_request_id else
                                     r.reproduction.number if r.reproduction_id else "")}
                         for r in acc.requests.select_related("unit", "reading_request", "reproduction")]}


def guard_activate(acc: PortalAccount, actor, data) -> None:
    """RG45 first visit: the agent checks the identity document; the reader card of module 136 is created."""
    doc = (data.get("id_document") or acc.id_document or "").strip()
    require(bool(doc), "RG45", _("Record the identity document checked at the desk."))
    from modules.contacts.models import Contact
    person = Contact.objects.filter(entity_id=acc.entity_id, email=acc.email).first() or Contact.objects.create(
        entity_id=acc.entity_id, kind="person", name=acc.full_name, email=acc.email, phone=acc.phone)
    reader = Reader(entity_id=acc.entity_id, contact=person, category=acc.category, id_document=doc,
                    research_topic=acc.research_topic, rules_accepted=True, valid_until=None, created_by=actor)
    ha.validate_reader(reader)
    reader.save()
    acc.reader, acc.id_document = reader, doc


# ── Online requests (RG48–RG52) ───────────────────────────────────────────────────────────────


def submit(acc: PortalAccount, data: dict) -> PortalRequest:
    """RG48 only an active account; RG49 the unit is visible (a derogation: published but not yet open);
    RG50 a visit date in the future, within P48 days; RG51 at most P49 open requests per account."""
    require(acc.status == PortalAccount.Status.ACTIVE, "RG48",
            _("Your account becomes active at your first visit to the reading room."))
    kind = data.get("kind") or PortalRequest.Kind.READING
    require(kind in PortalRequest.Kind.values, "RG49", _("Unknown kind of request."), "kind")
    u = DescriptionUnit.objects.filter(entity_id=acc.entity_id, pk=data.get("unit_id")).first()
    if kind == PortalRequest.Kind.DEROGATION:
        require(u is not None and u.status == "published" and not ha.is_open(u), "RG49",
                _("A derogation is only asked for a unit that is not yet open."), "unit_id")
        require(len((data.get("reason") or "").strip()) >= 20, "RG49",
                _("Explain the purpose of your research (20 characters at least)."), "reason")
    else:
        require(u is not None and is_visible(u), "RG49", _("This document cannot be requested."), "unit_id")
    rt, wanted = None, None
    if kind == PortalRequest.Kind.REPRODUCTION:
        require(acc.category.may_reproduce, "RG24", _("Your reader category may not order reproductions."))
        rt = ReproductionType.objects.filter(entity_id=acc.entity_id, code=data.get("reproduction_type"),
                                             is_active=True).first()
        require(rt is not None, "RG49", _("Choose the kind of reproduction."), "reproduction_type")
    else:
        try:
            wanted = dt.date.fromisoformat(str(data.get("wanted_on") or ""))
        except ValueError:
            wanted = None
        today = timezone.localdate()
        horizon = int(_p("portal.booking_days", acc.entity_id))
        require(wanted is not None and today <= wanted <= today + dt.timedelta(days=horizon), "RG50",
                _("Choose a visit date within the next %(n)s days.") % {"n": horizon}, "wanted_on")
    limit = int(_p("portal.max_open_requests", acc.entity_id))
    require(acc.requests.filter(status="submitted").count() < limit, "RG51",
            _("You already have %(n)s requests waiting.") % {"n": limit})
    r = PortalRequest.objects.create(entity_id=acc.entity_id, account=acc, kind=kind, unit=u, wanted_on=wanted,
                                     reason=(data.get("reason") or "")[:2000], reproduction_type=rt,
                                     pages=max(1, int(data.get("pages") or 1)))
    emit("historical_archives_portal.request.submitted", payload(r, kind=kind))
    return r


def cancel(acc: PortalAccount, pk: int) -> PortalRequest:
    r = acc.requests.filter(pk=pk).first()
    require(r is not None and r.status == PortalRequest.Status.SUBMITTED, "RG52",
            _("Only a request still waiting can be cancelled."))
    r.status, r.status_reason = PortalRequest.Status.CANCELLED, _("Cancelled by the reader")
    r.save(update_fields=["status", "status_reason"])
    return r


def guard_accept(r: PortalRequest, actor, data) -> None:
    """RG52 accepting creates the communication or the reproduction of module 136, whose own rules apply
    (RG22–RG24); a derogation needs the reference of the authorisation and the derogation right."""
    acc = r.account
    require(acc.reader_id is not None, "RG52", _("The account has no reader card."))
    if r.kind == PortalRequest.Kind.REPRODUCTION:
        o = ReproductionOrder(entity_id=r.entity_id, reader=acc.reader, unit=r.unit,
                              reproduction_type=r.reproduction_type, pages=r.pages, purpose=r.reason[:200],
                              created_by=actor)
        ha.validate_reproduction(o)
        assign_number(o, module=M, setting="numbering.reproduction_pattern", name="reproduction")
        o.save()
        r.reproduction = o
        return
    q = ReadingRequest(entity_id=r.entity_id, reader=acc.reader, unit=r.unit, wanted_on=r.wanted_on or
                       timezone.localdate(), created_by=actor)
    if r.kind == PortalRequest.Kind.DEROGATION:
        q.derogation, q.derogation_ref = True, (data.get("derogation_ref") or "").strip()
    ha.validate_request(q)
    assign_number(q, module=M, setting="numbering.request_pattern", name="request", on=q.wanted_on)
    q.save()
    from modules.historical_archives.workflows import request_flow
    request_flow.run(q, "approve", actor=actor)
    r.reading_request = q


def pending_accounts(entity_id: int) -> int:
    return PortalAccount.objects.filter(entity_id=entity_id, status="pending").count()
