"""Business rules of module 148 Public tenders (docs/02-fonctionnalites.md, RG01–RG17)."""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
import unicodedata
import zipfile
from collections.abc import Callable, Iterable
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni import collab
from omni.core.models import RecordAttachment
from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting
from omni.vertical import emit, payload, require

from .models import (
    Acceptance,
    Amendment,
    Appeal,
    Assessment,
    Bid,
    BidLot,
    Category,
    Competitor,
    Contract,
    Criterion,
    Guarantee,
    LossReason,
    Lot,
    Notice,
    Partner,
    Piece,
    PieceType,
    PriceLine,
    PublicHoliday,
    Question,
    RuleSet,
    Section,
    ServiceOrder,
    Statement,
    VaultDocument,
    Watch,
)

M = "public_tenders"
P = "public_tenders."
CENT = Decimal("0.01")

# Files of a piece kept by another application: fn(piece) -> [(file name, bytes)] (see addons/public_tenders_office).
PIECE_FILES: list[Callable[[Piece], list[tuple[str, bytes]]]] = []


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def actor_of(obj):
    return obj.updated_by or obj.created_by


def cents(v) -> Decimal:
    return Decimal(v).quantize(CENT, ROUND_HALF_UP)


def can(actor, verb: str, entity_id: int) -> bool:
    return has_perm(actor, P + verb, entity_id=entity_id)


def tell(obj, user_ids: Iterable[int | None], title: str, event: str, actor=None, slug: str = "") -> None:
    """N01–N08, through module 5 when it is installed."""
    from django.apps import apps
    if not apps.is_installed("modules.notifications"):
        return
    Notification = apps.get_model("omni_notifications", "Notification")
    link = f"/{collab.ENDPOINTS.get(obj._meta.label_lower, f'{M}/{slug}')}/{obj.pk}"
    Notification.objects.bulk_create([
        Notification(entity_id=obj.entity_id, recipient_id=uid, kind=M, event=event, title=title[:200],
                     link=f"/apps{link}", object_type=obj._meta.label_lower.removeprefix("omni_"),
                     object_id=str(obj.pk), params={})
        for uid in set(user_ids) if uid and uid != getattr(actor, "pk", None)])


# ── Attachments of the records ─────────────────────────────────────────────────────────────────
def files_of(obj) -> list[RecordAttachment]:
    return list(RecordAttachment.objects.filter(res_model=collab.res_model(obj), res_id=str(obj.pk)))


def read_file(a: RecordAttachment) -> bytes:
    if a.where:
        from omni import storage
        return b"".join(storage.from_ref(a.where, a.entity_id).open(a.storage_ref))
    with a.file.open("rb") as f:
        return f.read()


def attach(obj, actor, name: str, data: bytes, mime: str) -> RecordAttachment:
    from django.core.files.base import ContentFile

    from omni import storage
    a = RecordAttachment(entity_id=obj.entity_id, res_model=collab.res_model(obj), res_id=str(obj.pk), name=name[:200],
                         size=len(data), uploaded_by=actor, mime=mime)
    space, provider = storage.for_app(obj.entity_id, M, "attachments")
    if space is None:
        a.file = ContentFile(data, name=name)
    else:
        import uuid
        a.storage_ref = provider.save(f"attachments/{obj.entity_id}/{uuid.uuid4().hex}", io.BytesIO(data), len(data),
                                      mime)
        a.where = storage.space_ref(space)
    a.save()
    return a


# ── RG12 Working days ──────────────────────────────────────────────────────────────────────────
def _off(entity_id: int, saturday: bool) -> Callable[[dt.date], bool]:
    rows = list(PublicHoliday.objects.filter(entity_id=entity_id, archived_at__isnull=True)
                .values_list("date", "yearly"))
    once = {d for d, y in rows if not y}
    yearly = {(d.month, d.day) for d, y in rows if y}
    return lambda d: (d.weekday() == 6 or (d.weekday() == 5 and not saturday) or d in once
                      or (d.month, d.day) in yearly)


def working_days(day: dt.date, count: int, entity_id: int) -> dt.date:
    """RG12: the day `count` working days later (or earlier when negative). Texts differ on Saturdays: by default the
    result is the careful one, so a limit is never announced later than it may be."""
    mode = setting("working_days", entity_id)
    saturday = count > 0 if mode == "careful" else mode == "mon_sat"
    off, step = _off(entity_id, saturday), dt.timedelta(days=1 if count > 0 else -1)
    left = abs(count)
    while left:
        day += step
        left -= not off(day)
    return day


# ── SD02 Watch ─────────────────────────────────────────────────────────────────────────────────
def plain(text: str) -> str:
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t)


def _words(text: str) -> list[str]:
    return [w for w in (plain(x).strip() for x in (text or "").split(",")) if w]


def matches(w: Watch, n: Notice) -> bool:
    """RG02: at least one word (from the start of a word), none of the excluded ones, then the other filters."""
    text = plain(f"{n.title} {n.summary} {n.buyer.name} " + " ".join(n.lots.values_list("title", flat=True)))

    def found(word: str) -> bool:
        return re.search(rf"\b{re.escape(word)}", text) is not None
    words = _words(w.keywords)
    if (words and not any(map(found, words))) or any(map(found, _words(w.excluded))):
        return False
    if w.category and w.category != n.category or w.region and plain(w.region) not in plain(n.region):
        return False
    return not (n.amount and n.amount < w.min_amount)


def notice_rules(n: Notice, created: bool) -> None:
    require(n.published_on is None or n.published_on <= n.deadline.date(), "RG01",
            _("The deadline comes after the publication."), "deadline")
    require(n.opening_at is None or n.opening_at >= n.deadline, "RG01",
            _("The bids are opened after the deadline."), "opening_at")
    require(min(n.amount, n.bid_bond, n.file_price) >= 0, "RG01", _("An amount is never negative."), "amount")
    if not created:
        old = Notice.objects.get(pk=n.pk)
        if old.deadline != n.deadline:                    # the buyer moved the deadline: everyone concerned knows
            for b in n.bids.filter(status__in=Bid.OPEN):
                tell(b, [b.manager_id, *b.pieces.values_list("assignee_id", flat=True)],
                     _("New deadline for %(t)s: %(d)s") % {"t": n.reference, "d": _day(n.deadline)}, "deadline.moved")
                shift = n.deadline.date() - old.deadline.date()
                for piece in b.pieces.filter(status="todo", due_on__isnull=False):
                    piece.due_on += shift
                    piece.save(update_fields=["due_on"])


def _day(d) -> str:
    return (timezone.localtime(d) if isinstance(d, dt.datetime) else d).strftime("%d/%m/%Y")


def announce(n: Notice) -> int:
    """RG02, N01: tell the people whose alert matches a new notice."""
    who = [w.user_id for w in Watch.objects.filter(entity_id=n.entity_id, is_active=True, archived_at__isnull=True)
           if matches(w, n)]
    tell(n, who, _("New call for tenders: %(t)s") % {"t": n}, "notice.matched", actor=n.created_by)
    return len(set(who))


def watch_rules(w: Watch, created: bool) -> None:
    w.user = w.user or w.created_by
    require(bool(_words(w.keywords) or w.category or w.region or w.min_amount), "RG02",
            _("Give at least one word, a category, a region or an amount."), "keywords")


def lot_rules(lot: Lot, created: bool) -> None:
    require(lot.amount >= 0 and lot.bid_bond >= 0, "RG01", _("An amount is never negative."), "amount")


def answer(n: Notice, actor, data: dict) -> dict:
    """F03: open a response to a notice."""
    if not can(actor, "add_bid", n.entity_id):
        raise PermissionDenied(P + "add_bid")
    b = Bid(entity_id=n.entity_id, notice=n, created_by=actor, updated_by=actor)
    bid_rules(b, True)
    _number(b)
    b.save()
    return {"open": f"/apps/{M}/bids/{b.pk}"}


def _number(b: Bid) -> None:
    from omni.vertical import assign_number
    assign_number(b, module=M, setting="numbering.bid", name="bid")


# ── SD03 Response and decision ─────────────────────────────────────────────────────────────────
def default_rules(entity_id: int) -> RuleSet | None:
    return RuleSet.objects.filter(entity_id=entity_id, is_active=True, archived_at__isnull=True).order_by(
        "order", "id").first()


def bid_rules(b: Bid, created: bool) -> None:
    """RG03: one open response per notice, before its deadline."""
    n, actor = b.notice, actor_of(b)
    if created:
        require(n.status not in ("ignored", "cancelled"), "RG03", _("This notice is set aside or cancelled."),
                "notice_id")
        require(n.deadline > timezone.now(), "RG03", _("The deadline of this notice is past."), "notice_id")
        require(not n.bids.filter(status__in=(*Bid.OPEN, "submitted")).exists(), "RG03",
                _("A response to this notice is already open."), "notice_id")
        b.title, b.manager = b.title or n.title, b.manager or actor
        b.rules = b.rules or default_rules(b.entity_id)
        b.tax_rate = b.tax_rate or Decimal(str(setting("pricing.tax_rate", b.entity_id)))
        return
    old = Bid.objects.get(pk=b.pk)
    require(old.notice_id == b.notice_id, "RG03", _("The notice of a response does not change."), "notice_id")
    require(b.submitted_at is not None or not (b.result_on or b.loss_reason_id or b.opened_on), "RG13",
            _("The response is not submitted yet."), "result_on")
    for name in ("overhead_rate", "discount_rate", "tax_rate"):
        require(0 <= getattr(b, name) <= 100, "RG08", _("A rate is between 0 and 100."), name)
        if getattr(old, name) != getattr(b, name):
            _editable(b)
    compute(b, save=False)


def on_bid_created(b: Bid) -> None:
    Assessment.objects.bulk_create([
        Assessment(entity_id=b.entity_id, bid=b, criterion=c, created_by=b.created_by, updated_by=b.created_by)
        for c in Criterion.objects.filter(entity_id=b.entity_id, is_active=True, archived_at__isnull=True)])
    Notice.objects.filter(pk=b.notice_id, status__in=("new", "followed")).update(status="answered")
    tell(b, [b.manager_id], _("You are in charge of the response %(t)s") % {"t": b}, "bid.assigned", b.created_by)


def _editable(b: Bid) -> None:
    """RG07: a file ready or submitted is frozen; reopen it first."""
    require(b.status in ("study", "decision", "preparing"), "RG07",
            _("This response is no longer in preparation: reopen it first."))


def child_rules(obj, created: bool) -> None:
    _editable(obj.bid)


def bidlot_rules(x: BidLot, created: bool) -> None:
    _editable(x.bid)
    require(x.lot.notice_id == x.bid.notice_id, "RG03", _("This lot belongs to another notice."), "lot_id")
    Bid.objects.filter(pk=x.bid_id).update(all_lots=False)


def lots_of(b: Bid) -> list:
    if b.all_lots:
        return list(b.notice.lots.all())
    return [x.lot for x in b.lots.filter(archived_at__isnull=True).select_related("lot")]


def bond_required(b: Bid) -> Decimal:
    lots = sum((x.bid_bond for x in lots_of(b)), Decimal(0))
    return lots or b.notice.bid_bond


def assessment_rules(a: Assessment, created: bool) -> None:
    require(a.bid.status in ("study", "decision"), "RG04", _("The decision is already taken."))
    require(a.score is None or a.score <= 5, "RG04", _("A score is between 0 and 5."), "score")


def score_bid(b: Bid) -> None:
    rows = [(a.score, a.criterion.weight) for a in b.assessments.filter(archived_at__isnull=True)
            .select_related("criterion")]
    weight = sum(w for s, w in rows if s is not None)
    value = Decimal(sum(s * w for s, w in rows if s is not None) * 20) / weight if weight else None
    b.score = value.quantize(Decimal("0.1"), ROUND_HALF_UP) if value is not None else None
    Bid.objects.filter(pk=b.pk).update(score=b.score)


def guard_ask(b: Bid, actor, data: dict) -> None:
    rows = b.assessments.filter(archived_at__isnull=True)
    require(rows.exists() and not rows.filter(score__isnull=True).exists(), "RG04",
            _("Score every criterion of the grid first."), "score")
    b.asked_by = actor


def guard_decide(b: Bid, actor, data: dict) -> None:
    require(not (setting("decision.four_eyes", b.entity_id) and b.asked_by_id == actor.pk), "RG04",
            _("The person who asks for the decision does not take it."))


def guard_go(b: Bid, actor, data: dict) -> None:
    """RG04: a weak score or an eliminatory criterion at 0 needs a written reason."""
    guard_decide(b, actor, data)
    require(b.notice.deadline > timezone.now(), "RG03", _("The deadline of this notice is past."))
    weak = (b.score or 0) < setting("decision.min_score", b.entity_id)
    out = b.assessments.filter(score=0, criterion__eliminatory=True, archived_at__isnull=True).exists()
    reason = str(data.get("reason") or "").strip()
    require(bool(reason) or not (weak or out), "RG04",
            _("The score is too low or an eliminatory criterion is at 0: write why you answer anyway."), "reason")
    b.status_reason = reason[:500]


def effect_go(b: Bid, actor, data: dict) -> None:
    b.decided_by, b.decided_at = actor, timezone.now()
    fill_file(b, actor)
    tell(b, [b.manager_id, b.asked_by_id], _("Go: we answer %(t)s") % {"t": b}, "bid.go", actor)


def effect_no_go(b: Bid, actor, data: dict) -> None:
    b.decided_by, b.decided_at = actor, timezone.now()
    Notice.objects.filter(pk=b.notice_id, status="answered").update(status="ignored", status_reason=b.status_reason)
    tell(b, [b.manager_id, b.asked_by_id], _("No go: we do not answer %(t)s") % {"t": b}, "bid.no_go", actor)


# ── SD04 Response file and vault ───────────────────────────────────────────────────────────────
def vault_rules(d: VaultDocument, created: bool) -> None:
    if d.expires_on is None and d.issued_on and d.type and d.type.validity_months:
        d.expires_on = add_months(d.issued_on, d.type.validity_months)
    require(not (d.issued_on and d.expires_on and d.expires_on < d.issued_on), "RG06",
            _("The document expires before it is issued."), "expires_on")


def add_months(day: dt.date, months: int) -> dt.date:
    y, m = divmod(day.month - 1 + months, 12)
    y, m = day.year + y, m + 1
    last = (dt.date(y + m // 12, m % 12 + 1, 1) - dt.timedelta(days=1)).day
    return dt.date(y, m, min(day.day, last))


def best_vault(type_id: int, entity_id: int, day: dt.date) -> VaultDocument | None:
    rows = VaultDocument.objects.filter(entity_id=entity_id, type_id=type_id, archived_at__isnull=True).filter(
        Q(expires_on__isnull=True) | Q(expires_on__gte=day))
    return rows.order_by("-issued_on", "-id").first()


def fill_file(b: Bid, actor, data=None) -> Bid:
    """RG05: the usual documents of the category, with their due date and the valid document of the vault."""
    _editable(b)
    day = b.notice.deadline.date()
    known = set(b.pieces.values_list("type_id", flat=True))
    for t in PieceType.objects.filter(entity_id=b.entity_id, is_active=True, archived_at__isnull=True,
                                      category__in=("", b.notice.category)).exclude(pk__in=[k for k in known if k]):
        Piece.objects.create(entity_id=b.entity_id, bid=b, type=t, section=t.section, order=t.order, title=t.name,
                             mandatory=t.mandatory, assignee=b.manager,
                             due_on=max(timezone.localdate(), day - dt.timedelta(days=t.days_before)),
                             vault=best_vault(t.pk, b.entity_id, day), created_by=actor, updated_by=actor)
    return b


def piece_rules(x: Piece, created: bool) -> None:
    _editable(x.bid)
    if not created:
        require(x.status == "todo", "RG06", _("Put this document back to « to do » before changing it."))
    require(x.vault is None or x.vault.archived_at is None, "RG06", _("This document of the vault is archived."),
            "vault_id")


def files_of_piece(x: Piece) -> list[tuple[str, bytes]]:
    out = [(a.name, read_file(a)) for a in files_of(x)]
    if x.vault:
        out += [(a.name, read_file(a)) for a in files_of(x.vault)]
    for source in PIECE_FILES:
        out += source(x)
    return out


def _has_content(x: Piece) -> bool:
    return bool(files_of(x) or x.vault or any(source(x) for source in PIECE_FILES))


def guard_piece_ready(x: Piece, actor, data: dict) -> None:
    """RG06: a file or a document of the vault, still valid on the deadline."""
    _editable(x.bid)
    require(_has_content(x), "RG06", _("Attach the file or choose a document of the vault."), "vault_id")
    _still_valid(x)
    x.prepared_by = actor


def _still_valid(x: Piece) -> None:
    if x.vault:
        day = x.bid.notice.deadline.date()
        require(x.vault.valid_on(day), "RG06", _("« %(t)s » is no longer valid on %(d)s, day of the deadline.") % {
            "t": x.vault, "d": _day(day)}, "vault_id")


def guard_piece_approve(x: Piece, actor, data: dict) -> None:
    _editable(x.bid)
    require(not (setting("file.four_eyes", x.entity_id) and x.prepared_by_id == actor.pk), "RG06",
            _("The person who prepared a document does not check it."))
    _still_valid(x)


def guard_piece(x: Piece, actor, data: dict) -> None:
    _editable(x.bid)


def missing(b: Bid) -> list[str]:
    """RG07: what still prevents the deposit, in plain words."""
    out = []
    for x in b.pieces.filter(mandatory=True, archived_at__isnull=True).exclude(status__in=("approved", "skipped")):
        out.append(_("Document not checked: %(t)s") % {"t": x.title})
    day = b.notice.deadline.date()
    for x in b.pieces.filter(status="approved", vault__isnull=False).select_related("vault"):
        if not x.vault.valid_on(day):
            out.append(_("Document no longer valid on the deadline: %(t)s") % {"t": x.title})
    need = bond_required(b)
    if need:
        extra = b.rules.bid_bond_extra_days if b.rules else 0
        until = day + dt.timedelta(days=b.notice.validity_days + extra)
        bonds = b.guarantees.filter(kind="bid", status__in=("issued", "delivered"), expires_on__gte=until)
        if (bonds.aggregate(n=Sum("amount"))["n"] or 0) < need:
            out.append(_("Bid bond of %(a)s missing, valid until %(d)s at least") % {"a": f"{need:,.0f}".replace(
                ",", " "), "d": _day(until)})
    if not b.total:
        out.append(_("No price: fill in the price schedule"))
    group = b.partners.filter(archived_at__isnull=True).exclude(role="subcontractor")
    if group.exists():
        if group.aggregate(n=Sum("share"))["n"] != 100:
            out.append(_("The shares of the group do not add up to 100 %"))
        if group.filter(role="leader").count() != 1:
            out.append(_("The group needs one leader"))
    if not b.all_lots and not lots_of(b):
        out.append(_("Choose the lots answered"))
    return out


def check_file(b: Bid, actor, data=None) -> list[str]:
    """F05: completeness check, at any time."""
    return missing(b) or [_("The file is complete.")]


def guard_ready(b: Bid, actor, data: dict) -> None:
    gaps = missing(b)
    require(not gaps, "RG07", " · ".join(gaps))
    low = b.margin_rate < Decimal(str(setting("pricing.min_margin", b.entity_id)))
    reason = str(data.get("reason") or "").strip()
    require(not low or (bool(reason) and can(actor, "decide_bid", b.entity_id)), "RG08",
            _("The margin is under the minimum: a person who may decide writes why it is accepted."), "reason")
    if low:
        b.margin_reason = reason[:500]


def _slug(text: str) -> str:
    return re.sub(r"[^\w.-]+", "_", unicodedata.normalize("NFKC", text)).strip("_")[:90] or "document"


def build_package(b: Bid, actor, data=None) -> dict:
    """F06: one .zip with the three envelopes and the price schedule, attached to the response."""
    out, seen = io.BytesIO(), set()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for i, section in enumerate(Section, 1):
            folder = f"{i}_{_slug(str(section.label))}"
            rows = b.pieces.filter(section=section, archived_at__isnull=True).exclude(status="skipped")
            for n, x in enumerate(rows.select_related("vault"), 1):
                for name, content in files_of_piece(x):
                    ext = name.rsplit(".", 1)[-1][:8] if "." in name else "bin"
                    path, k = f"{folder}/{n:02d}_{_slug(x.title)}.{ext}", 1
                    while path in seen:
                        k += 1
                        path = f"{folder}/{n:02d}_{_slug(x.title)}_{k}.{ext}"
                    seen.add(path)
                    z.writestr(path, content)
        z.writestr(f"3_{_slug(str(Section.FINANCIAL.label))}/{_slug(str(_('Price schedule')))}.csv", price_csv(b))
    name = f"{_slug(b.number or str(b.pk))}_{timezone.localtime():%Y%m%d_%H%M}.zip"
    attach(b, actor, name, out.getvalue(), "application/zip")
    return {"file": name, "documents": len(seen)}


def price_csv(b: Bid) -> bytes:
    f = io.StringIO()
    w = csv.writer(f, delimiter=";")
    w.writerow([str(_(x)) for x in ("Item no.", "Description", "Unit", "Quantity", "Unit price", "Total")])

    def safe(v: str) -> str:                              # never a formula once opened in a spreadsheet
        return f"'{v}" if v[:1] in "=+-@\t" else v
    for x in b.prices.filter(archived_at__isnull=True):
        w.writerow([safe(x.code), safe(x.label), safe(x.unit), *(str(v).replace(".", ",") for v in (
            x.quantity.normalize().__format__("f"), x.unit_price, x.total))])
    return ("\ufeff" + f.getvalue()).encode()


# ── SD05 Pricing, partners, guarantees ─────────────────────────────────────────────────────────
def price_rules(x: PriceLine, created: bool) -> None:
    _editable(x.bid)
    require(x.quantity > 0 and x.unit_cost >= 0 and x.unit_price >= 0, "RG08",
            _("Quantity above zero, cost and price never negative."), "quantity")
    require(x.lot is None or x.lot.notice_id == x.bid.notice_id, "RG03", _("This lot belongs to another notice."),
            "lot_id")
    x.total_cost, x.total = cents(x.quantity * x.unit_cost), cents(x.quantity * x.unit_price)
    if created and not x.order:
        x.order = (x.bid.prices.order_by("-order").values_list("order", flat=True).first() or 0) + 10


def compute(b: Bid, save: bool = True) -> Bid:
    """RG08: totals of the response; the overheads weigh on the cost, the discount on the price."""
    sums = b.prices.filter(archived_at__isnull=True).aggregate(c=Sum("total_cost"), p=Sum("total"))
    cost = cents((sums["c"] or 0) * (1 + b.overhead_rate / 100))
    price = cents((sums["p"] or 0) * (1 - b.discount_rate / 100))
    b.total_cost, b.total, b.total_incl = cost, price, cents(price * (1 + b.tax_rate / 100))
    b.margin_rate = cents((price - cost) * 100 / price) if price else Decimal(0)
    if save:
        Bid.objects.filter(pk=b.pk).update(total_cost=b.total_cost, total=b.total, total_incl=b.total_incl,
                                           margin_rate=b.margin_rate)
    return b


def apply_margin(b: Bid, actor, data: dict) -> Bid:
    """F07: unit prices from the unit costs, the overheads and a margin on the price."""
    _editable(b)
    if not can(actor, "change_priceline", b.entity_id):
        raise PermissionDenied(P + "change_priceline")
    margin = number(data["margin_rate"] if "margin_rate" in data else "")
    require(margin is not None and 0 <= margin < 100, "RG08", _("A margin is between 0 and 99 %."), "margin_rate")
    for x in b.prices.filter(archived_at__isnull=True, unit_cost__gt=0):
        x.unit_price = cents(x.unit_cost * (1 + b.overhead_rate / 100) / (1 - margin / 100))
        x.updated_by = actor
        price_rules(x, False)
        x.save()
    return compute(b)


def number(raw) -> Decimal | None:
    try:
        return Decimal(re.sub(r"[\s\u00a0\u202f%]", "", str(raw)).replace(",", "."))
    except InvalidOperation:
        return None


def partner_rules(x: Partner, created: bool) -> None:
    _editable(x.bid)
    require(0 <= x.share <= 100, "RG09", _("A share is between 0 and 100 %."), "share")
    require(not (x.role == "subcontractor" and x.contact is None), "RG09", _("Choose the subcontractor."),
            "contact_id")


def guarantee_rules(g: Guarantee, created: bool) -> None:
    require(bool(g.bid_id) != bool(g.contract_id), "RG10", _("Choose a response or a contract."), "bid_id")
    require((g.kind == "bid") == bool(g.bid_id), "RG10",
            _("A bid bond belongs to a response, the other guarantees to a contract."), "kind")
    require(g.amount > 0, "RG10", _("The amount is above zero."), "amount")
    require(not (g.issued_on and g.expires_on and g.expires_on < g.issued_on), "RG10",
            _("The guarantee expires before it is issued."), "expires_on")


def guard_issue(g: Guarantee, actor, data: dict) -> None:
    """RG10: complete, and within the limits of the applicable rules."""
    require(bool(g.reference and g.issued_on and g.expires_on), "RG10",
            _("Give the reference, the date of issue and the end of validity."), "reference")
    c = g.contract
    if c is None or c.rules is None:
        return
    share = g.amount * 100 / c.current_amount if c.current_amount else Decimal(0)
    if g.kind == "performance":
        low, high = c.rules.performance_min, c.rules.performance_max
        require(low <= share <= high, "RG10", _("A performance bond is between %(a)s and %(b)s %% of the contract.") % {
            "a": f"{low:f}".rstrip("0").rstrip("."), "b": f"{high:f}".rstrip("0").rstrip(".")}, "amount")
    if g.kind == "retention":
        require(share <= c.rules.retention_max, "RG10", _("Above the maximum retention."), "amount")


def effect_release(g: Guarantee, actor, data: dict) -> None:
    g.released_on = timezone.localdate()


# ── SD06 Deposit, result, appeals ──────────────────────────────────────────────────────────────
def parse_moment(raw) -> dt.datetime:
    text = str(raw or "").strip()
    if not text:
        return timezone.now()
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%d/%m/%Y %Hh%M"):
        try:
            return timezone.make_aware(dt.datetime.strptime(text[:16], fmt))
        except ValueError:
            continue
    require(False, "RG11", _("Write the date and the time, for example 15/03/2027 09:30."), "submitted_at")
    raise AssertionError


def guard_submit(b: Bid, actor, data: dict) -> None:
    """RG11: before the deadline, with the receipt of the buyer; the file is checked once more."""
    at, receipt = parse_moment(data.get("submitted_at")), str(data["receipt"] if "receipt" in data else "").strip()
    require(bool(receipt), "RG11", _("Write the number of the receipt or of the online deposit."), "receipt")
    require(at <= timezone.now() + dt.timedelta(minutes=5), "RG11", _("This date is in the future."), "submitted_at")
    require(at <= b.notice.deadline, "RG11", _("The deadline was %(d)s: this deposit is late.") % {
        "d": timezone.localtime(b.notice.deadline).strftime("%d/%m/%Y %H:%M")}, "submitted_at")
    require(not (setting("submission.proof", b.entity_id) and not files_of(b)), "RG11",
            _("Attach the proof of deposit to the response."))
    gaps = missing(b)
    require(not gaps, "RG07", " · ".join(gaps))
    b.submitted_at, b.receipt = at, receipt[:120]


def effect_submit(b: Bid, actor, data: dict) -> None:
    b.guarantees.filter(kind="bid", status="issued").update(status="delivered")
    tell(b, [b.manager_id, b.decided_by_id], _("Response submitted: %(t)s") % {"t": b}, "bid.submitted", actor)


def _result_day(b: Bid, raw) -> None:
    if raw:
        try:
            b.result_on = dt.date.fromisoformat(str(raw)[:10])
        except ValueError:
            require(False, "RG13", _("Unreadable date."), "result_on")
    b.result_on = b.result_on or timezone.localdate()
    require(b.result_on >= b.submitted_at.date(), "RG13", _("The result comes after the deposit."), "result_on")


def guard_win(b: Bid, actor, data: dict) -> None:
    _result_day(b, data.get("result_on"))
    amount = number(data.get("amount") or b.total_incl)
    require(amount is not None and amount > 0, "RG13", _("Give the amount of the award."), "amount")


def effect_win(b: Bid, actor, data: dict) -> None:
    """RG13: the contract is opened with the rules and the amount of the award."""
    c = Contract(entity_id=b.entity_id, bid=b, buyer=b.notice.buyer, title=b.title, rules=b.rules,
                 category=b.notice.category, manager=b.manager, reference=b.notice.reference,
                 amount=number(data.get("amount") or b.total_incl), created_by=actor, updated_by=actor)
    if b.rules and b.notice.category != Category.INTELLECTUAL:
        c.retention_rate = b.rules.retention_max
    contract_rules(c, True)
    from omni.vertical import assign_number
    assign_number(c, module=M, setting="numbering.contract", name="contract")
    c.save()
    tell(b, [b.manager_id, b.decided_by_id], _("Won: %(t)s") % {"t": b}, "bid.won", actor)


def guard_lose(b: Bid, actor, data: dict) -> None:
    _result_day(b, data.get("result_on"))
    chosen = data["loss_reason_id"] if "loss_reason_id" in data else 0
    b.loss_reason = LossReason.objects.filter(pk=chosen or 0, entity_id=b.entity_id).first() or b.loss_reason
    require(b.loss_reason is not None, "RG13", _("Choose the reason of the loss."), "loss_reason_id")


def effect_lose(b: Bid, actor, data: dict) -> None:
    limit = working_days(b.result_on, b.rules.appeal_result, b.entity_id) if b.rules else None
    bonds = b.guarantees.filter(kind="bid", status__in=("issued", "delivered")).count()
    text = _("Lost: %(t)s") % {"t": b}
    if limit:
        text += " · " + _("appeal possible until %(d)s") % {"d": _day(limit)}
    if bonds:
        text += " · " + _("ask for the bid bond back")
    tell(b, [b.manager_id, b.decided_by_id], text, "bid.lost", actor)


def effect_cancel(b: Bid, actor, data: dict) -> None:
    tell(b, [b.manager_id, b.decided_by_id], _("Cancelled: %(t)s") % {"t": b}, "bid.cancelled", actor)


def after_deposit(obj, created: bool) -> None:
    require(obj.bid.submitted_at is not None, "RG13", _("The response is not submitted yet."), "bid_id")


def appeal_rules(a: Appeal, created: bool) -> None:
    """RG12: the last day comes from the stage and from the applicable rules."""
    b, r = a.bid, a.bid.rules
    require(a.stage != "result" or b.result_on is not None, "RG12", _("Record the result first."), "stage")
    a.limit_on = None
    opened = b.opened_on or timezone.localtime(b.notice.opening_at or b.notice.deadline).date()
    if r:
        a.limit_on = {
            "file": lambda: working_days(opened, -r.appeal_before_opening, b.entity_id),
            "opening": lambda: working_days(opened, r.appeal_opening, b.entity_id),
            "technical": lambda: working_days(opened, r.appeal_technical, b.entity_id),
            "result": lambda: working_days(b.result_on, r.appeal_result, b.entity_id)}[a.stage]()


def effect_appeal_sent(a: Appeal, actor, data: dict) -> None:
    raw = data.get("sent_on")
    try:
        a.sent_on = dt.date.fromisoformat(str(raw)[:10]) if raw else timezone.localdate()
    except ValueError:
        require(False, "RG12", _("Unreadable date."), "sent_on")
    a.late = bool(a.limit_on and a.sent_on > a.limit_on)


def guard_appeal(a: Appeal, actor, data: dict) -> None:
    require(bool(a.facts.strip()), "RG12", _("An appeal states a fact and the rule that was broken."), "facts")


# ── SD07 Contract and execution ────────────────────────────────────────────────────────────────
def contract_rules(c: Contract, created: bool) -> None:
    require(c.amount >= 0, "RG14", _("An amount is never negative."), "amount")
    if created:
        c.rules, c.manager = c.rules or default_rules(c.entity_id), c.manager or actor_of(c)
    if c.rules:
        top = c.rules.advance_max_supplies if c.category == Category.SUPPLIES else c.rules.advance_max
        require(c.advance_rate <= top, "RG14", _("The advance is limited to %(n)s %%.") % {
            "n": f"{top:f}".rstrip("0").rstrip(".")}, "advance_rate")
        require(c.retention_rate <= c.rules.retention_max, "RG14", _("The retention is limited to %(n)s %%.") % {
            "n": f"{c.rules.retention_max:f}".rstrip("0").rstrip(".")}, "retention_rate")
    refresh(c, save=False)


def refresh(c: Contract, save: bool = True) -> Contract:
    """RG14: amount with the signed amendments; end = start + duration + amendments + suspensions."""
    signed = Amendment.objects.filter(contract_id=c.pk, signed_on__isnull=False, archived_at__isnull=True) \
        if c.pk else Amendment.objects.none()
    sums = signed.aggregate(a=Sum("amount_change"), d=Sum("days_change"))
    c.current_amount = c.amount + (sums["a"] or 0)
    orders = list(ServiceOrder.objects.filter(contract_id=c.pk, archived_at__isnull=True).order_by(
        "effective_on", "id")) if c.pk else []
    c.start_on = next((o.effective_on for o in orders if o.kind == "start"), None)
    paused, stop = 0, None
    for o in orders:
        if o.kind == "suspend" and stop is None:
            stop = o.effective_on
        elif o.kind == "resume" and stop:
            paused, stop = paused + (o.effective_on - stop).days, None
    c.end_on = c.start_on + dt.timedelta(days=max(0, c.duration_days + (sums["d"] or 0)) + paused) \
        if c.start_on and c.duration_days else None
    if save:
        Contract.objects.filter(pk=c.pk).update(current_amount=c.current_amount, start_on=c.start_on, end_on=c.end_on)
    return c


def _running(c: Contract) -> None:
    require(c.status not in Contract.FINAL, "RG14", _("This contract is closed."), "contract_id")


def amendment_rules(a: Amendment, created: bool) -> None:
    _running(a.contract)
    require(a.contract.current_amount + (a.amount_change if a.signed_on else 0) >= 0, "RG14",
            _("An amount is never negative."), "amount_change")


ORDER_FROM = {"start": ("awarded",), "suspend": ("running",), "resume": ("suspended",)}
ORDER_TO = {"start": "running", "suspend": "suspended", "resume": "running"}


def order_rules(o: ServiceOrder, created: bool) -> None:
    """RG15: a service order moves the contract; it is not rewritten afterwards."""
    c = o.contract
    _running(c)
    if not created:
        old = ServiceOrder.objects.get(pk=o.pk)
        require(old.kind == o.kind or "other" == old.kind == o.kind, "RG15",
                _("The kind of a service order does not change."), "kind")
        return
    if o.kind in ORDER_FROM:
        require(c.status in ORDER_FROM[o.kind], "RG15", _("The contract is « %(s)s »: this order is not possible.") % {
            "s": c.get_status_display()}, "kind")
    last = c.orders.order_by("-effective_on").first()
    require(last is None or o.effective_on >= last.effective_on, "RG15",
            _("A service order comes after the previous one."), "effective_on")


def on_order(o: ServiceOrder, created: bool) -> None:
    if created and o.kind in ORDER_TO:
        Contract.objects.filter(pk=o.contract_id).update(status=ORDER_TO[o.kind])
        emit(P + "contract.moved", payload(o.contract, o.created_by, order=o.kind))
    refresh(Contract.objects.get(pk=o.contract_id))


def penalty(c: Contract, days: int | None = None) -> Decimal:
    """RG16: two rates per calendar day of delay, on the initial amount, up to the maximum."""
    r, days = c.rules, c.days_late if days is None else days
    if r is None or days <= 0:
        return Decimal(0)
    first = min(days, r.penalty_days)
    due = c.amount * (first * r.penalty_rate + (days - first) * r.penalty_rate_after) / 1000
    return min(cents(due), cents(c.current_amount * r.penalty_max / 100))


def estimate_penalties(c: Contract, actor, data=None) -> dict:
    return {str(_("days late")): c.days_late, str(_("penalties")): str(penalty(c))}


def statement_rules(x: Statement, created: bool) -> None:
    """RG16: retention, recovery of the advance and penalties are deducted; the total stays within the contract."""
    c = x.contract
    _running(c)
    require(x.status == "draft", "RG16", _("A statement sent is no longer changed."))
    require(x.gross > 0 and x.penalties >= 0, "RG16", _("The amount is above zero."), "gross")
    others = c.statements.exclude(pk=x.pk).exclude(status="rejected").filter(archived_at__isnull=True)
    x.retention = x.advance_recovered = Decimal(0)
    if x.is_advance:
        require(not others.filter(is_advance=True).exists(), "RG16", _("The advance is already claimed."),
                "is_advance")
        limit = cents(c.amount * c.advance_rate / 100)
        require(x.gross <= limit, "RG16", _("The advance of this contract is limited to %(n)s.") % {"n": limit},
                "gross")
        require(x.penalties == 0, "RG16", _("No penalty on an advance."), "penalties")
    else:
        require(c.start_on is not None, "RG16", _("The contract has not started."), "contract_id")
        before = others.filter(is_advance=False).aggregate(g=Sum("gross"), r=Sum("advance_recovered"),
                                                           p=Sum("penalties"))
        done = (before["g"] or 0) + x.gross
        require(done <= c.current_amount, "RG16", _("The statements would exceed the amount of the contract."),
                "gross")
        x.retention = cents(x.gross * c.retention_rate / 100)
        if c.guarantees.filter(kind="retention", status__in=("issued", "delivered")).exists():
            x.retention = Decimal(0)                      # a bond replaces the retention
        x.advance_recovered = _recovery(c, others, done, before["r"] or Decimal(0), x.gross)
        if c.rules:
            top = cents(c.current_amount * c.rules.penalty_max / 100)
            require((before["p"] or 0) + x.penalties <= top, "RG16", _("The penalties are limited to %(n)s.") % {
                "n": top}, "penalties")
    x.net = x.gross - x.retention - x.advance_recovered - x.penalties
    require(x.net >= 0, "RG16", _("The deductions exceed the amount of the period."), "penalties")


def _recovery(c: Contract, others, done: Decimal, taken: Decimal, gross: Decimal) -> Decimal:
    paid = others.filter(is_advance=True).aggregate(n=Sum("gross"))["n"] or Decimal(0)
    if not paid or not c.current_amount:
        return Decimal(0)
    low, high = (c.rules.advance_from, c.rules.advance_to) if c.rules else (Decimal(0), Decimal(100))
    progress = done * 100 / c.current_amount
    part = Decimal(1) if progress >= high else max(Decimal(0), (progress - low) / (high - low))
    return min(gross, max(Decimal(0), cents(paid * part) - taken))


def effect_paid(x: Statement, actor, data: dict) -> None:
    tell(x, [x.contract.manager_id], _("Statement %(n)s paid") % {"n": x}, "statement.paid", actor)


def acceptance_rules(a: Acceptance, created: bool) -> None:
    c = a.contract
    if created:
        _running(c)
        require(a.kind != "final" or c.provisional_on is not None, "RG17",
                _("The provisional acceptance comes first."), "kind")
        require(a.kind != "provisional" or c.status == "running", "RG17", _("The contract is not in progress."),
                "contract_id")
        if a.kind == "final" and a.pronounced:
            due = add_months(c.provisional_on, c.warranty_months)
            require(a.held_on >= due, "RG17", _("The warranty runs until %(d)s.") % {"d": _day(due)}, "held_on")
            open_ = c.acceptances.filter(kind="provisional", pronounced=True, lifted_on__isnull=True).exclude(
                reserves="").exists()
            require(not open_, "RG17", _("Reservations are not lifted yet."), "held_on")
    else:
        old = Acceptance.objects.get(pk=a.pk)
        require((old.kind, old.pronounced, old.held_on) == (a.kind, a.pronounced, a.held_on), "RG17",
                _("An acceptance recorded is no longer changed, except its reservations."))
    require(a.lifted_on is None or a.lifted_on >= a.held_on, "RG17", _("The reservations are lifted afterwards."),
            "lifted_on")


def on_acceptance(a: Acceptance, created: bool) -> None:
    """RG17: provisional acceptance starts the warranty; final acceptance closes the contract."""
    if not created or not a.pronounced:
        return
    c = a.contract
    if a.kind == "provisional":
        Contract.objects.filter(pk=c.pk).update(provisional_on=a.held_on, status="provisional")
        text = _("Provisional acceptance: warranty until %(d)s") % {"d": _day(add_months(a.held_on, c.warranty_months))}
    else:
        Contract.objects.filter(pk=c.pk).update(final_on=a.held_on, status="closed")
        text = _("Final acceptance: ask for the retention and the bonds back")
    tell(c, [c.manager_id], f"{text} · {c}", "contract.accepted", a.created_by)
    emit(P + "contract.moved", payload(c, a.created_by, order=a.kind))


def retained(c: Contract) -> Decimal:
    return c.statements.exclude(status="rejected").aggregate(n=Sum("retention"))["n"] or Decimal(0)


# ── Daily task ─────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def daily(entity_id: int, today: dt.date | None = None) -> dict:
    """N03–N08: what expires soon, once per document and per stage; notices past their deadline are set aside."""
    today = today or timezone.localdate()
    soon = today + dt.timedelta(days=setting("alerts.days", entity_id))
    n = {"closed": 0, "alerts": 0}
    n["closed"] = Notice.objects.filter(entity_id=entity_id, status__in=("new", "followed"),
                                        deadline__date__lt=today).update(
        status="ignored", status_reason=_("Deadline past"))
    steps = {15, 7, 3, 1, 0}
    for b in Bid.objects.filter(entity_id=entity_id, status__in=Bid.OPEN).select_related("notice"):
        left = (b.notice.deadline.date() - today).days
        if left in steps:
            tell(b, [b.manager_id], _("%(n)s day(s) left to submit %(t)s") % {"n": left, "t": b}, "bid.deadline")
            n["alerts"] += 1

    def once(rows, who, text, event):
        for x in rows:
            if x.alerted_on is None or (today - x.alerted_on).days >= 7:
                tell(x, [who(x)], text(x), event)
                type(x).objects.filter(pk=x.pk).update(alerted_on=today)
                n["alerts"] += 1
    once(Piece.objects.filter(entity_id=entity_id, status="todo", due_on__lt=today, archived_at__isnull=True,
                              bid__status="preparing"),
         lambda x: x.assignee_id or x.bid.manager_id, lambda x: _("Late: %(t)s") % {"t": x}, "piece.late")
    once(VaultDocument.objects.filter(entity_id=entity_id, archived_at__isnull=True, expires_on__lte=soon,
                                      expires_on__gte=today - dt.timedelta(days=30)),
         lambda x: x.owner_id or x.created_by_id,
         lambda x: _("To renew: %(t)s, valid until %(d)s") % {"t": x, "d": _day(x.expires_on)}, "vault.expiring")
    once(Guarantee.objects.filter(entity_id=entity_id, status__in=("issued", "delivered"), expires_on__lte=soon),
         lambda x: (x.bid or x.contract).manager_id,
         lambda x: _("Guarantee %(t)s ends on %(d)s") % {"t": x, "d": _day(x.expires_on)}, "guarantee.expiring")
    once(Appeal.objects.filter(entity_id=entity_id, status="draft", limit_on__gte=today,
                               limit_on__lte=today + dt.timedelta(days=3)),
         lambda x: x.bid.manager_id,
         lambda x: _("Last day to send the appeal: %(d)s") % {"d": _day(x.limit_on)}, "appeal.limit")
    once([c for c in Contract.objects.filter(entity_id=entity_id, status="running") if c.end_on and c.end_on <= soon],
         lambda x: x.manager_id, lambda x: _("%(t)s ends on %(d)s") % {"t": x, "d": _day(x.end_on)}, "contract.ending")
    once([c for c in Contract.objects.filter(entity_id=entity_id, status="provisional")
          if c.provisional_on and add_months(c.provisional_on, c.warranty_months) <= today],
         lambda x: x.manager_id, lambda x: _("Warranty over: ask for the final acceptance of %(t)s") % {"t": x},
         "contract.warranty")
    return n


def question_rules(q: Question, created: bool) -> None:
    require(not (q.answered_on and q.asked_on and q.answered_on < q.asked_on), "RG01",
            _("The answer comes after the question."), "answered_on")


def competitor_rules(x: Competitor, created: bool) -> None:
    after_deposit(x, created)
    if x.winner:
        other = x.bid.competitors.filter(winner=True, archived_at__isnull=True).exclude(pk=x.pk).exists()
        require(not other or bool(lots_of(x.bid)), "RG13", _("There is already a winner."), "winner")


# ── Imports (F02, F07): the last .xlsx or .csv file attached to the record ─────────────────────
NOTICE_COLUMNS = {
    "reference": ("reference", "numero", "n°", "ref"), "title": ("objet", "title", "subject", "intitule"),
    "deadline": ("date limite", "deadline", "limite", "cloture"),
    "published_on": ("publie", "publication", "published"), "category": ("categorie", "category", "nature"),
    "region": ("region", "lieu", "ville"), "amount": ("montant", "amount", "estimation", "budget"),
    "bid_bond": ("caution", "bid bond", "garantie"), "url": ("lien", "url", "web"),
    "summary": ("resume", "summary", "description")}
PRICE_COLUMNS = {
    "code": ("n° prix", "numero", "code", "item", "n°"), "label": ("designation", "description", "libelle"),
    "unit": ("unite", "unit "), "quantity": ("quantite", "qte", "quantity"),
    "unit_cost": ("cout", "unit cost", "debourse"), "unit_price": ("prix unitaire", "unit price", "pu")}
CATEGORY_WORDS = {"travaux": "works", "work": "works", "fourniture": "supplies", "suppl": "supplies",
                  "intellect": "intellectual", "etude": "intellectual", "consult": "intellectual",
                  "service": "services"}
MAX_ROWS = 5000


def _table(obj) -> list[list]:
    a = next((x for x in reversed(sorted(files_of(obj), key=lambda x: x.pk))
              if x.name.lower().endswith((".csv", ".xlsx"))), None)
    require(a is not None, "RG18", _("Attach an Excel (.xlsx) or CSV file to this record first."))
    raw = read_file(a)
    if a.name.lower().endswith(".xlsx"):
        import openpyxl
        try:
            sheet = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True).worksheets[0]
            rows = [list(r) for r in sheet.iter_rows(values_only=True, max_row=MAX_ROWS + 1)]
        except Exception:                                 # noqa: BLE001 — a damaged file is an answer, not a crash
            require(False, "RG18", _("This file cannot be read."))
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", "replace")
        first = text.split("\n", 1)[0]
        rows = list(csv.reader(io.StringIO(text), delimiter=max(";,\t", key=first.count)))[:MAX_ROWS + 1]
    return [r for r in rows if any(str(c or "").strip() for c in r)]


def _columns(head: list, names: dict[str, tuple]) -> dict[str, int]:
    out: dict[str, int] = {}
    titles = [plain(str(h or "").replace("°", "o")).strip() + " " for h in head]
    for key, words in names.items():
        for w in words:
            w = plain(w.replace("°", "o"))
            hit = next((i for i, h in enumerate(titles) if i not in out.values() and h.startswith(w)), None)
            if hit is None:
                hit = next((i for i, h in enumerate(titles) if i not in out.values() and len(w) > 3 and w in h), None)
            if hit is not None:
                out[key] = hit
                break
    return out


def _when(v) -> dt.datetime | None:
    if isinstance(v, dt.datetime):
        return timezone.make_aware(v) if timezone.is_naive(v) else v
    if isinstance(v, dt.date):
        return timezone.make_aware(dt.datetime.combine(v, dt.time(12)))
    text = str(v or "").strip()
    for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y %Hh%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            d = dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
        return timezone.make_aware(d if "%H" in fmt else d.replace(hour=12))
    return None


def _report(created: int, skipped: int, errors: list[str], dry_run: bool) -> dict:
    return {str(_("simulation")) if dry_run else str(_("import")): created, str(_("already known")): skipped,
            str(_("errors")): " · ".join(errors[:20]) or "0"}


def _yes(v) -> bool:
    return str(v).lower() in ("true", "1", "on", "yes")


def import_notices(buyer, actor, data: dict) -> dict:
    """F02: notices of a buyer, from a file attached to the buyer; a simulation writes nothing."""
    if not can(actor, "add_notice", buyer.entity_id):
        raise PermissionDenied(P + "add_notice")
    dry_run = _yes(data.get("dry_run"))
    rows = _table(buyer)
    cols = _columns(rows[0], NOTICE_COLUMNS)
    for key in ("reference", "title", "deadline"):
        require(key in cols, "RG18", _("Column missing: %(t)s.") % {"t": Notice._meta.get_field(key).verbose_name})
    known = set(buyer.notices.values_list("reference", flat=True))
    created = skipped = 0
    errors: list[str] = []
    from omni.vertical import assign_number
    for i, row in enumerate(rows[1:], 2):
        def cell(key, row=row):
            j = cols.get(key)
            v = row[j] if j is not None and j < len(row) else None
            return v.strip() if isinstance(v, str) else v
        ref, title, deadline = str(cell("reference") or "")[:190], str(cell("title") or "")[:300], _when(
            cell("deadline"))
        if not ref or not title or deadline is None:
            errors.append(_("line %(n)s: reference, subject or deadline unreadable") % {"n": i})
            continue
        if ref in known:
            skipped += 1
            continue
        known.add(ref)
        nature = plain(cell("category") or "")
        published = _when(cell("published_on"))
        url = str(cell("url") or "")
        n = Notice(entity_id=buyer.entity_id, buyer=buyer, reference=ref, title=title, deadline=deadline,
                   published_on=published.date() if published else None,
                   category=next((c for w, c in CATEGORY_WORDS.items() if w in nature), Category.SUPPLIES),
                   region=str(cell("region") or buyer.region)[:120], summary=str(cell("summary") or ""),
                   amount=number(cell("amount") or 0) or 0, bid_bond=number(cell("bid_bond") or 0) or 0,
                   url=url[:500] if url.startswith(("http://", "https://")) else "",
                   created_by=actor, updated_by=actor)
        try:
            notice_rules(n, True)
        except Exception as e:                            # noqa: BLE001 — every line of the report says why
            errors.append(_("line %(n)s: %(e)s") % {"n": i, "e": " ".join(getattr(e, "messages", [str(e)]))})
            continue
        created += 1
        if not dry_run:
            assign_number(n, module=M, setting="numbering.notice", name="notice")
            n.save()
    return _report(created, skipped, errors, dry_run)


def import_prices(b: Bid, actor, data: dict) -> dict:
    """F07: price schedule of the buyer, from a file attached to the response; a known item number is updated."""
    _editable(b)
    if not can(actor, "add_priceline", b.entity_id):
        raise PermissionDenied(P + "add_priceline")
    return read_prices(b, actor, _table(b), _yes(data.get("dry_run")))


def read_prices(b: Bid, actor, rows: list[list], dry_run: bool = False) -> dict:
    """RG18: price lines from the rows of a table, whatever they come from (file, sheet of the office)."""
    _editable(b)
    # The header is the first line that names the description: tender files often start with a title.
    top = next((i for i, r in enumerate(rows[:20]) if "label" in _columns(r, PRICE_COLUMNS)
                and "quantity" in _columns(r, PRICE_COLUMNS)), None)
    require(top is not None, "RG18", _("The file needs the columns « description » and « quantity »."))
    cols = _columns(rows[top], PRICE_COLUMNS)
    known = {x.code: x for x in b.prices.filter(archived_at__isnull=True).exclude(code="")}
    created = updated = 0
    errors: list[str] = []
    for i, row in enumerate(rows[top + 1:], top + 2):
        def cell(key, row=row):
            j = cols.get(key)
            return row[j] if j is not None and j < len(row) else None
        label, qty = str(cell("label") or "").strip()[:300], number(cell("quantity") or "")
        if not label or qty is None or qty <= 0:
            if label and cell("quantity") not in (None, ""):
                errors.append(_("line %(n)s: quantity unreadable") % {"n": i})
            continue                                      # a chapter title or a sub-total
        code = str(cell("code") or "").strip()[:30]
        x = known.get(code) or PriceLine(entity_id=b.entity_id, bid=b, code=code, created_by=actor)
        x.label, x.unit, x.quantity, x.updated_by = label, str(cell("unit") or "").strip()[:20], qty, actor
        for key in ("unit_cost", "unit_price"):
            if (v := number(cell(key) if cell(key) is not None else "")) is not None:
                setattr(x, key, v)
        created, updated = created + (x.pk is None), updated + (x.pk is not None)
        if not dry_run:
            price_rules(x, x.pk is None)
            x.save()
            if code:
                known[code] = x
    if not dry_run:
        compute(b)
    out = _report(created, 0, errors, dry_run)
    out[str(_("updated"))] = updated
    out.pop(str(_("already known")))
    return out
