"""Documents of a response (148) written in the editors of the office (147). The response decides who reads and who
writes; a piece checked or submitted can only be read."""
from __future__ import annotations

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.office import kinds
from modules.office import services as office
from modules.office.models import Document as Page
from modules.public_tenders import services as tenders
from modules.public_tenders.models import Bid, Piece
from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied
from omni.vertical import require

ADDON = PREFIX = "public_tenders_office"
HEAD = ("N°", "Désignation", "Unité", "Quantité", "Coût unitaire", "Prix unitaire", "Total")


def of(d: Page) -> Piece | Bid | None:
    kind, pk = d.source.split(":")[1:3]
    model = {"piece": Piece, "prices": Bid}[kind]
    return model.objects.filter(pk=pk).first()


def level(d: Page, user) -> str:
    """RG01: the rights of the response; writing stops when the piece is ready or the response is frozen."""
    obj = of(d)
    if obj is None or obj.archived_at or not is_enabled(ADDON, d.entity_id):
        return ""
    if isinstance(obj, Piece):
        view, change = "view_piece", "change_piece"
        open_ = obj.status == "todo" and obj.bid.status in ("study", "decision", "preparing")
    else:
        view, change = "view_priceline", "change_priceline"
        open_ = obj.status in ("study", "decision", "preparing")
    if open_ and tenders.can(user, change, d.entity_id):
        return "edit"
    return "view" if tenders.can(user, view, d.entity_id) else ""


def _page(source: str) -> Page | None:
    return Page.objects.filter(source=source).first()


def _open(page: Page, actor) -> dict:
    if not level(page, actor):
        raise PermissionDenied("public_tenders.view_piece")
    return {"open": f"/office/{page.pk}"}


@transaction.atomic
def write_online(piece: Piece, actor, data=None) -> dict:
    """RG02: one live copy per piece, from its last attached file an editor can read, otherwise empty."""
    piece = Piece.objects.select_for_update().get(pk=piece.pk)
    require(is_enabled(ADDON, piece.entity_id), "RG02", _("This application is not enabled."))
    source = f"{PREFIX}:piece:{piece.pk}"
    page = _page(source)
    if page is None:
        if not tenders.can(actor, "change_piece", piece.entity_id):
            raise PermissionDenied("public_tenders.change_piece")
        page = _from_file(piece, actor)
        if page is None:
            editors = kinds.enabled(piece.entity_id)
            kind = editors.get("word") or editors.get("note")
            require(kind is not None, "RG02", _("Install the Word or Notes editor first."))
            page = office.create(actor=actor, entity_id=piece.entity_id, name=piece.title, kind=kind.code,
                                 content=kind.from_markdown(f"# {piece.title}\n\n"))
        page.name, page.source = piece.title, source
        page.save(update_fields=["name", "source"])
    return _open(page, actor)


def _from_file(piece: Piece, actor) -> Page | None:
    for a in sorted(tenders.files_of(piece), key=lambda a: -a.pk):
        ext = office.extension(a.name)
        if ext in ("docx", "xlsx", "pptx") and kinds.for_extension(ext, piece.entity_id):
            page = office.receive(actor=actor, entity_id=piece.entity_id,
                                  file=ContentFile(tenders.read_file(a), name=a.name))
            if page.kind != "file":
                return page
            page.trashed_at = timezone.now()
            office.purge(page)
    return None


def files(piece: Piece) -> list[tuple[str, bytes]]:
    """RG03: what was written here goes into the response file, in the format of its editor."""
    page = _page(f"{PREFIX}:piece:{piece.pk}")
    if page is None or not page.text.strip() or page.text.strip() == piece.title:
        return []
    kind = kinds.enabled(page.entity_id).get(page.kind)
    if kind is None:
        return []
    fmt = kind.exporter("docx") or next(f for f in kind.formats if f.dump)
    return [(f"{page.name}.{fmt.ext}", office.export(page, fmt.ext)[0])]


# ── Price schedule ─────────────────────────────────────────────────────────────────────────────
def _content(b: Bid) -> dict:
    cells: dict = {}
    head = {"b": True, "bg": "#dbe7f5"}
    for c, text in enumerate(HEAD):
        cells[f"{'ABCDEFG'[c]}1"] = {"v": text, "s": head}
    rows = list(b.prices.filter(archived_at__isnull=True))
    for r, x in enumerate(rows, 2):
        for col, v in (("A", x.code), ("B", x.label), ("C", x.unit)):
            if v:
                cells[f"{col}{r}"] = {"v": v}
        for col, v in (("D", x.quantity), ("E", x.unit_cost), ("F", x.unit_price)):
            cells[f"{col}{r}"] = {"v": float(v), "s": {"fmt": "#,##0.##"}}
        cells[f"G{r}"] = {"f": f"=D{r}*F{r}", "v": float(x.total), "s": {"fmt": "#,##0.00"}}
    return {"sheets": [{"name": _("Prices"), "rows": max(200, len(rows) + 100), "cols": 12, "cells": cells,
                        "widths": {"B": 340}}]}


@transaction.atomic
def open_prices(b: Bid, actor, data=None) -> dict:
    """RG04: the price schedule in a sheet; « Save in » sends the lines back to the response."""
    b = Bid.objects.select_for_update().get(pk=b.pk)
    require(is_enabled(ADDON, b.entity_id), "RG02", _("This application is not enabled."))
    require("sheet" in kinds.enabled(b.entity_id), "RG04", _("Install the Excel editor first."))
    source = f"{PREFIX}:prices:{b.pk}"
    page = _page(source)
    if page is None:
        if not tenders.can(actor, "change_priceline", b.entity_id):
            raise PermissionDenied("public_tenders.change_priceline")
        page = office.create(actor=actor, entity_id=b.entity_id, name=_("Prices of %(t)s") % {"t": b.number or b.title},
                             kind="sheet", content=_content(b), source=source)
    return _open(page, actor)


def publish(d: Page, actor) -> Page:
    """RG04: a line with a known number is updated, a new one is added, none is removed."""
    b = of(d)
    require(isinstance(b, Bid), "RG04", _("This document stays in its response: nothing to send back."))
    from addons.office_sheets import book
    first = d.content["sheets"][0]
    rows = [[book.typed(c).get("v", "") if c else "" for c in row] for row in book.lines(first)]
    if not (tenders.can(actor, "add_priceline", b.entity_id) and tenders.can(actor, "change_priceline", b.entity_id)):
        raise PermissionDenied("public_tenders.change_priceline")
    tenders.read_prices(b, actor, rows)
    return d


def origin(d: Page) -> dict:
    obj = of(d)
    if obj is None:
        return {}
    b = obj.bid if isinstance(obj, Piece) else obj
    return {"label": str(b), "href": f"/apps/public_tenders/bids/{b.pk}"}
