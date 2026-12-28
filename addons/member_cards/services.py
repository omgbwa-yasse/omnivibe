"""Rules of the member cards add-on (RG01–RG06). Each source module gives, through a provider, who may hold a
card and what is printed on it; the add-on numbers, dates, renders (SVG with QR code) and checks the cards."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from html import escape

from django.apps import apps
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import add_months, assign_number, require

from .models import Card, CardTemplate

M = "member_cards"


@dataclass
class Holder:
    holder: str
    title: str = ""
    organisation: str = ""
    member_number: str = ""
    valid_until: dt.date | None = None
    details: tuple[str, ...] = ()
    eligible: bool = True
    why: str = ""


def _model(label: str):
    app, name = label.split(".")
    return apps.get_model(f"omni_{app}", name)


# ── RG01 providers: one per source module ────────────────────────────────────────────────────
def _church(entity_id, ref):
    m = _model("church.Member").objects.select_related("contact").get(entity_id=entity_id, pk=ref)
    groups = [g.group.name for g in m.groups.filter(left_on__isnull=True).select_related("group")[:2]]
    return Holder(str(m.contact), "Membre", "", m.number, None, tuple(groups),
                  m.status == "member", _("Only an admitted member has a card."))


def _associations(entity_id, ref):
    from modules.associations.services import current_mandates, is_up_to_date

    m = _model("associations.Member").objects.select_related("contact", "association", "category", "section").get(
        entity_id=entity_id, pk=ref)
    lines = [x.office.name for x in current_mandates(m)][:1] + ([m.section.name] if m.section_id else [])
    ok = m.status == "active" and is_up_to_date(m)
    return Holder(str(m.contact), m.category.name, m.association.name, m.number, m.card_valid_until, tuple(lines),
                  ok, _("Only an active member up to date with the dues has a card."))


def _memberships(entity_id, ref):
    m = _model("memberships.Member").objects.select_related("contact", "category").get(entity_id=entity_id, pk=ref)
    return Holder(str(m.contact), str(m.category), "", m.number, m.paid_until, (),
                  m.state == "active", _("Only an active member has a card."))


def _contact(entity_id, ref, business: bool):
    c = _model("contacts.Contact").objects.select_related("company").get(entity_id=entity_id, pk=ref)
    lines = tuple(x for x in (c.phone, c.email) if x) if business else ()
    return Holder(c.name, c.job_title, c.company.name if c.company_id else "", "", None, lines,
                  c.kind == "person" and (business or c.company_id is not None),
                  _("A staff card is for a person attached to a company."))


PROVIDERS = {
    "church": ("modules.church", _church),
    "associations": ("modules.associations", _associations),
    "memberships": ("modules.memberships", _memberships),
    "staff": ("modules.contacts", lambda e, r: _contact(e, r, False)),
    "business": ("modules.contacts", lambda e, r: _contact(e, r, True)),
}


def holder_of(source: str, entity_id: int, ref) -> Holder:
    app, fn = PROVIDERS[source]
    require(apps.is_installed(app), "RG01", _("The source module is not installed."), "source")
    try:
        return fn(entity_id, ref)
    except Exception as exc:  # noqa: BLE001 — unknown record or wrong id
        if "DoesNotExist" in type(exc).__name__ or isinstance(exc, ValueError):
            require(False, "RG01", _("No such record in this entity."), "record_ref")
        raise


# ── RG02–RG04 issue, renew, revoke ───────────────────────────────────────────────────────────
def validate_card(card: Card) -> None:
    """RG02 the holder is eligible in his module; RG03 a new card replaces the valid one; dates and number."""
    if card.pk:
        return
    h = holder_of(card.template.source, card.entity_id, card.record_ref)
    require(h.eligible, "RG02", h.why, "record_ref")
    today = timezone.localdate()
    months = card.template.validity_months
    card.source = card.template.source
    card.issued_on = today
    card.valid_until = h.valid_until or (add_months(today, months) if months else None)
    card.holder, card.title, card.organisation = h.holder, h.title, h.organisation
    card.member_number, card.details = h.member_number, list(h.details)
    Card.objects.filter(template=card.template, record_ref=card.record_ref, status="issued").update(
        status="replaced", status_reason=_("New card issued"))
    assign_number(card, module=M, setting="numbering.card_pattern", name="card")


def issue(*, template: CardTemplate, record_ref, actor) -> Card:
    card = Card(entity_id=template.entity_id, template=template, record_ref=str(record_ref), created_by=actor)
    validate_card(card)
    card.save()
    return card


def issue_batch(template: CardTemplate, actor, data) -> dict:
    """RG04 issue a card to every eligible holder of the source that has no valid card yet."""
    refs = [str(r) for r in (data.get("record_refs") or candidates(template, data))]
    have = set(Card.objects.filter(template=template, status="issued").values_list("record_ref", flat=True))
    done, skipped = 0, []
    for ref in refs:
        if ref in have:
            continue
        h = holder_of(template.source, template.entity_id, ref)
        if not h.eligible:
            skipped.append({"record_ref": ref, "holder": h.holder, "why": h.why})
            continue
        issue(template=template, record_ref=ref, actor=actor)
        done += 1
    return {"issued": done, "skipped": skipped}


def candidates(template: CardTemplate, data: dict) -> list:
    e = template.entity_id
    src = template.source
    if src == "church":
        return list(_model("church.Member").objects.filter(entity_id=e, status="member").values_list("pk", flat=True))
    if src == "associations":
        qs = _model("associations.Member").objects.filter(entity_id=e, status="active")
        if data.get("association_id"):
            qs = qs.filter(association_id=data["association_id"])
        return list(qs.values_list("pk", flat=True))
    if src == "memberships":
        return list(_model("memberships.Member").objects.filter(entity_id=e, state="active")
                    .values_list("pk", flat=True))
    qs = _model("contacts.Contact").objects.filter(entity_id=e, kind="person", archived_at__isnull=True)
    if data.get("company_id"):
        qs = qs.filter(company_id=data["company_id"])
    elif src == "staff":
        qs = qs.filter(company__isnull=False)
    return list(qs.values_list("pk", flat=True))


def renew(card: Card, actor, data) -> dict:
    """RG03 a fresh card for the same holder (the current one is marked replaced)."""
    require(card.status == "issued", "RG03", _("Only a valid card is renewed."))
    new = issue(template=card.template, record_ref=card.record_ref, actor=actor)
    return {"id": new.pk, "number": new.number, "valid_until": new.valid_until.isoformat() if new.valid_until else None}


# ── RG05 checking ────────────────────────────────────────────────────────────────────────────
def state(card: Card) -> str:
    if card.status != "issued":
        return card.status
    if card.valid_until and card.valid_until < timezone.localdate():
        return "expired"
    return "valid"


def verify(token: str) -> dict:
    """RG05 public check of a QR code: who, which organisation, valid or not (nothing else is disclosed)."""
    card = Card.objects.filter(token=token).select_related("template").first()
    if card is None:
        return {"state": "unknown"}
    return {"state": state(card), "holder": card.holder, "organisation": card.organisation or card.template.header,
            "number": card.number, "valid_until": card.valid_until.isoformat() if card.valid_until else None}


def verify_url(card: Card) -> str:
    base = (get_setting(M, "verify.base_url", entity=card.entity_id) or "").rstrip("/")
    return f"{base}/api/v1/member_cards/verify/{card.token}"


# ── RG06 rendering ───────────────────────────────────────────────────────────────────────────
def render(card: Card, actor=None, data=None) -> dict:
    """R01 the card as SVG (front and back), ready to print at 85.6 × 54 mm."""
    t = card.template
    land = t.layout == "landscape"
    w, h = (856, 540) if land else (540, 856)
    head = escape(t.header or card.organisation or str(card.entity))
    qr = ""
    if t.show_qr:
        import segno

        q = segno.make(verify_url(card), error="m")
        size = 150
        qr = (f'<g transform="translate({w - size - 30},{h - size - 60})">'
              f'{_qr_svg(q, size)}</g>')
    lines = "".join(
        f'<text x="40" y="{300 + i * 34}" font-size="24" fill="#334155">{escape(str(x))}</text>'
        for i, x in enumerate([card.title, *card.details][:4]) if x)
    until = card.valid_until.strftime("%d/%m/%Y") if card.valid_until else "—"
    front = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="85.6mm" height="54mm">'
        f'<rect width="{w}" height="{h}" rx="28" fill="#ffffff" stroke="#cbd5e1"/>'
        f'<rect width="{w}" height="120" rx="28" fill="{t.primary_color}"/>'
        f'<rect y="92" width="{w}" height="28" fill="{t.primary_color}"/>'
        f'<rect y="120" width="{w}" height="8" fill="{t.accent_color}"/>'
        f'<text x="40" y="76" font-size="34" font-weight="700" fill="#ffffff">{head}</text>'
        f'<text x="40" y="200" font-size="40" font-weight="700" fill="#0f172a">{escape(card.holder)}</text>'
        f'<text x="40" y="250" font-size="26" fill="{t.primary_color}">N° {escape(card.member_number or card.number)}'
        f'</text>{lines}'
        f'<text x="40" y="{h - 30}" font-size="22" fill="#64748b">Valable jusqu\'au {until} · {escape(card.number)}'
        f'</text>{qr}</svg>'
    )
    back = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="85.6mm" height="54mm">'
        f'<rect width="{w}" height="{h}" rx="28" fill="{t.primary_color}"/>'
        f'<foreignObject x="40" y="40" width="{w - 80}" height="{h - 120}"><div xmlns="http://www.w3.org/1999/xhtml" '
        f'style="color:#fff;font:24px sans-serif;white-space:pre-line">{escape(t.back_text)}</div></foreignObject>'
        f'<text x="40" y="{h - 40}" font-size="22" fill="#e2e8f0">{escape(t.footer)}</text></svg>'
    )
    return {"number": card.number, "state": state(card), "front_svg": front, "back_svg": back,
            "verify_url": verify_url(card) if t.show_qr else None}


def _qr_svg(q, size: int) -> str:
    matrix = list(q.matrix)
    n = len(matrix) + 4
    cell = size / n
    rects = "".join(f'<rect x="{(x + 2) * cell:.2f}" y="{(y + 2) * cell:.2f}" width="{cell:.2f}" height="{cell:.2f}"/>'
                    for y, row in enumerate(matrix) for x, v in enumerate(row) if v)
    return f'<rect width="{size}" height="{size}" fill="#fff"/><g fill="#000">{rects}</g>'
