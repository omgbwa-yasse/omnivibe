"""Rules of module 71 (RG01–RG10)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import emit, payload, require

from . import marc
from .models import Fine, Hold, Item, ItemType, Loan, Patron, Record

M = "library"
ZERO = Decimal("0")


def _p(key, e):
    return get_setting(M, key, entity=e)


def validate_record(r: Record) -> None:
    """RG01 a record has a title (245 / 200); access points are derived from the MARC data."""
    ap = marc.access_points(r.format, r.marc or {})
    require(ap["title"], "RG01", _("The record has no title (245$a in MARC 21, 200$a in UNIMARC)."), "marc")
    for k, v in ap.items():
        setattr(r, k, v)
    r.source_id = r.source_id or marc.control(r.marc, "001")


@transaction.atomic
def import_marcxml(*, entity_id: int, data, fmt: str, actor, dry_run: bool = False, with_items: bool = True) -> dict:
    """F02 import from Koha or PMB (MARCXML). RG02 duplicates (same ISBN, or same 001 from the same source)
    are skipped; holdings (952 / 995) become items; a dry run reports without writing."""
    ensure_perm(actor, f"{M}.add_record", entity_id=entity_id)
    report = {"created": 0, "duplicates": 0, "items": 0, "errors": []}
    default_type = ItemType.objects.filter(entity_id=entity_id).order_by("order").first()
    for i, rec in enumerate(marc.parse_marcxml(data), 1):
        r = Record(entity_id=entity_id, format=fmt, marc=rec, created_by=actor)
        try:
            validate_record(r)
        except Exception as e:  # noqa: BLE001 — reported per record
            report["errors"].append({"record": i, "error": str(e)})
            continue
        dup = Record.objects.filter(entity_id=entity_id).filter(
            (Q(isbn=r.isbn) & ~Q(isbn="")) | (Q(source_id=r.source_id) & ~Q(source_id=""))).exists()
        if dup:
            report["duplicates"] += 1
            continue
        report["created"] += 1
        if dry_run:
            continue
        r.save()
        if with_items:
            tag, bc, cn, ty, br = marc.HOLDINGS[fmt]
            for f in rec["fields"]:
                if f.get("tag") != tag:
                    continue
                sf = dict(f["subfields"])
                if not sf.get(bc) or Item.objects.filter(entity_id=entity_id, barcode=sf[bc]).exists():
                    continue
                it = ItemType.objects.filter(entity_id=entity_id, code=sf.get(ty, "")).first() or default_type
                Item.objects.create(entity_id=entity_id, record=r, barcode=sf[bc], call_number=sf.get(cn, ""),
                                    item_type=it, location=sf.get(br, ""), created_by=actor)
                report["items"] += 1
    if dry_run:
        transaction.set_rollback(True)
    return report


def export_marcxml(*, entity_id: int, ids=None) -> str:
    """F03 export (MARCXML) with holdings in 952 / 995 according to each record's format."""
    out = []
    qs = Record.objects.filter(entity_id=entity_id)
    if ids:
        qs = qs.filter(pk__in=ids)
    for r in qs.prefetch_related("items__item_type"):
        rec = {"leader": r.marc.get("leader", ""), "fields": [f for f in r.marc.get("fields", [])
                                                               if f.get("tag") not in ("952", "995")]}
        tag, bc, cn, ty, br = marc.HOLDINGS[r.format]
        for it in r.items.exclude(status="withdrawn"):
            rec["fields"].append({"tag": tag, "ind1": " ", "ind2": " ", "subfields": [
                [bc, it.barcode], [cn, it.call_number], [ty, it.item_type.code], [br, it.location]]})
        out.append(rec)
    return marc.to_marcxml(out)


def opac_search(*, entity_id: int, q: str = "", limit: int = 50) -> list[dict]:
    """F04 OPAC: public search on title, author, subjects, ISBN; availability per record."""
    qs = Record.objects.filter(entity_id=entity_id, published=True, archived_at__isnull=True)
    for word in q.split():
        qs = qs.filter(Q(title__icontains=word) | Q(author__icontains=word) | Q(subjects__icontains=word)
                       | Q(isbn=word))
    out = []
    for r in qs.order_by("title")[:limit]:
        items = list(r.items.exclude(status="withdrawn"))
        out.append({"id": r.pk, "title": r.title, "author": r.author, "year": r.year, "publisher": r.publisher,
                    "isbn": r.isbn, "items": len(items),
                    "available": sum(1 for i in items if i.status == "available"),
                    "call_numbers": sorted({i.call_number for i in items if i.call_number})})
    return out


def fines_due(p: Patron) -> Decimal:
    s = p.fines.aggregate(a=Sum("amount"), p=Sum("paid"))
    return (s["a"] or ZERO) - (s["p"] or ZERO)


@transaction.atomic
def checkout(*, item: Item, patron: Patron, actor, on: dt.date | None = None) -> Loan:
    """F05 loan. RG03 patron valid (not expired, not blocked, fines below the category ceiling);
    RG04 maximum loans of the category; RG05 loanable item on shelf, or held for this very patron."""
    ensure_perm(actor, f"{M}.circulate_item", entity_id=item.entity_id)
    on = on or timezone.localdate()
    item = Item.objects.select_for_update().get(pk=item.pk)
    cat = patron.category
    require(not patron.blocked and patron.expires_on >= on, "RG03", _("Membership expired or blocked."))
    require(not cat.max_fines or fines_due(patron) <= cat.max_fines, "RG03", _("Unpaid fines above the limit."))
    require(patron.loans.filter(returned_on__isnull=True).count() < cat.max_loans, "RG04",
            _("Maximum of %(n)s loans reached.") % {"n": cat.max_loans})
    require(item.item_type.loanable, "RG05", _("This item is for reference only."))
    hold = Hold.objects.filter(item=item, status="ready").first()
    require(item.status == "available" or (hold and hold.patron_id == patron.pk), "RG05",
            _("The item is not available."))
    if hold:
        hold.status = "fulfilled"
        hold.save(update_fields=["status"])
    loan = Loan.objects.create(entity_id=item.entity_id, item=item, patron=patron, issued_on=on,
                               due_on=on + dt.timedelta(days=item.item_type.loan_days), created_by=actor)
    Item.objects.filter(pk=item.pk).update(status="on_loan")
    emit("library.item.checked_out", payload(loan, actor, barcode=item.barcode))
    return loan


@transaction.atomic
def checkin(*, item: Item, actor, on: dt.date | None = None) -> dict:
    """F06 return. RG06 late fine = days late × category fine (after P01 days of grace); RG07 the item goes
    to the first waiting hold (ready P02 days) or back on shelf."""
    ensure_perm(actor, f"{M}.circulate_item", entity_id=item.entity_id)
    on = on or timezone.localdate()
    loan = Loan.objects.select_for_update().filter(item=item, returned_on__isnull=True).first()
    require(loan is not None, "RG06", _("This item is not on loan."))
    loan.returned_on = on
    late = (on - loan.due_on).days
    if late > int(_p("fine.grace_days", item.entity_id)):
        loan.fine = loan.patron.category.fine_per_day * late
        if loan.fine:
            Fine.objects.create(entity_id=item.entity_id, patron=loan.patron, loan=loan, reason="late",
                                amount=loan.fine)
    loan.save(update_fields=["returned_on", "fine"])
    hold = Hold.objects.filter(record=item.record, status="waiting").order_by("created_at").first()
    if hold:
        hold.item, hold.status = item, "ready"
        hold.ready_until = on + dt.timedelta(days=int(_p("hold.pickup_days", item.entity_id)))
        hold.save(update_fields=["item", "status", "ready_until"])
        Item.objects.filter(pk=item.pk).update(status="on_hold")
        emit("library.hold.ready", payload(hold, actor, patron=hold.patron_id))
    else:
        Item.objects.filter(pk=item.pk).update(status="available")
    return {"fine": loan.fine, "hold_for": hold.patron_id if hold else None}


def renew(loan: Loan, actor, data=None) -> Loan:
    """F07 RG08 renewal: not overdue, within the category's renewals, no one waiting for the title."""
    ensure_perm(actor, f"{M}.circulate_item", entity_id=loan.entity_id)
    on = timezone.localdate()
    require(loan.returned_on is None and loan.due_on >= on, "RG08", _("Overdue or returned loans are not renewed."))
    require(loan.renewals < loan.patron.category.max_renewals, "RG08", _("No renewals left."))
    require(not Hold.objects.filter(record=loan.item.record, status="waiting").exists(), "RG08",
            _("Another patron is waiting for this title."))
    loan.renewals += 1
    loan.due_on = on + dt.timedelta(days=loan.item.item_type.loan_days)
    loan.save(update_fields=["renewals", "due_on"])
    return loan


def validate_hold(h: Hold) -> None:
    """RG09 a hold only on a record with loanable items and none on shelf; one per patron and title."""
    if h.pk:
        return
    items = h.record.items.exclude(status__in=["withdrawn", "lost"])
    require(items.filter(item_type__loanable=True).exists(), "RG09", _("No loanable copy."))
    require(not items.filter(status="available").exists(), "RG09", _("A copy is on the shelf."))
    require(not Hold.objects.filter(record=h.record, patron=h.patron, status__in=["waiting", "ready"]).exists(),
            "RG09", _("Already reserved."))


def declare_lost(item: Item, actor, data) -> Item:
    """RG10 a lost item is charged at its price (or P03) to the borrower and leaves the catalogue counts."""
    ensure_perm(actor, f"{M}.circulate_item", entity_id=item.entity_id)
    loan = Loan.objects.filter(item=item, returned_on__isnull=True).first()
    if loan:
        Fine.objects.create(entity_id=item.entity_id, patron=loan.patron, loan=loan, reason="lost",
                            amount=item.price or Decimal(str(_p("lost.default_price", item.entity_id))))
        loan.returned_on = timezone.localdate()
        loan.save(update_fields=["returned_on"])
    Item.objects.filter(pk=item.pk).update(status="lost")
    item.status = "lost"
    return item


def overdue(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R01 overdue loans (recall letters)."""
    on = on or timezone.localdate()
    return [{"barcode": l.item.barcode, "title": l.item.record.title, "card": l.patron.card_number,
             "due": l.due_on, "days": (on - l.due_on).days}
            for l in Loan.objects.filter(entity_id=entity_id, returned_on__isnull=True, due_on__lt=on)
            .select_related("item__record", "patron")]


def circulation_stats(*, entity_id: int, year: int) -> dict:
    """R02 loans per document type and per patron category; never borrowed items."""
    loans = Loan.objects.filter(entity_id=entity_id, issued_on__year=year)
    by_type: dict = {}
    for l in loans.select_related("item__record", "patron__category"):
        by_type[l.item.record.doc_type] = by_type.get(l.item.record.doc_type, 0) + 1
    never = Item.objects.filter(entity_id=entity_id, loans__isnull=True).exclude(status="withdrawn").count()
    return {"loans": loans.count(), "by_type": by_type, "never_borrowed": never}


def opac_view(request, entity_id: int):
    """Public OPAC endpoint (no authentication): GET /api/v1/library/opac/<entity>?q=…"""
    from django.http import JsonResponse
    return JsonResponse({"results": opac_search(entity_id=entity_id, q=request.GET.get("q", ""))},
                        json_dumps_params={"ensure_ascii": False})
