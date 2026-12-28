"""Landing pages.

RG01 — a page is online only with a headline and a CRM capture form of the same entity (`publish`); its public
       address is /lp/<address> (served by the back end, no sign-in).
RG02 — the form posts to the CRM's own public service `submit_form` (honeypot, rate limit per IP, allowed sites,
       consent, lead created, scored and assigned): the page adds nothing to those rules; the campaign code goes
       as utm_campaign.
RG03 — each view counts a visit, each accepted submission a conversion; rate = conversions / visits.
RG04 — everything typed is escaped; the colour is a #rrggbb code; images are https links only.
"""
from __future__ import annotations

import re

from django.db.models import F
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils.html import escape

from omni.sector import RuleError, emit, transition

from .models import Page

S = Page.State


@receiver(pre_save, sender=Page)
def _check(sender, instance: Page, **_):
    p = instance
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", p.color or ""):
        raise RuleError("RG04", "Colour expected as #rrggbb.", "color")
    if p.image_url and not p.image_url.lower().startswith("https://"):
        raise RuleError("RG04", "Images are https links.", "image_url")
    if not isinstance(p.sections, list) or any(not isinstance(s, dict) for s in p.sections):
        raise RuleError("RG04", "Sections are a list of {title, text}.", "sections")
    if p.form_id and p.form.entity_id != p.entity_id:
        raise RuleError("RG01", "Choose a capture form of the entity.", "form")


def publish(p: Page, *, actor=None, **_):
    if not p.form_id:
        raise RuleError("RG01", "Choose the CRM capture form first.", "form")
    if not p.headline.strip():
        raise RuleError("RG01", "Write the headline.", "headline")
    transition(p, S.PUBLISHED, allowed=(S.DRAFT, S.ARCHIVED), action="publish")
    p.save()
    emit("marketing_landing_pages.published", p, url=f"/lp/{p.slug}")
    return p


def unpublish(p: Page, *, actor=None, **_):
    transition(p, S.ARCHIVED, allowed=(S.PUBLISHED,), action="unpublish")
    p.save()
    return p


def rate(p: Page) -> float:
    return round(100 * p.conversions / p.visits, 1) if p.visits else 0.0


def render(p: Page, *, message: str = "", error: str = "") -> str:
    e = escape
    sections = "".join(f'<section><h2>{e(s.get("title", ""))}</h2><p>{e(s.get("text", ""))}</p></section>'
                       for s in p.sections)
    fields = [("contact_name", "Nom et prénom", "text", True), ("company_name", "Société", "text", False),
              ("email", "Courriel", "email", False), ("phone", "Téléphone", "tel", False)]
    form = "" if message else (
        f'<form method="post" action="/api/v1/lp/{e(p.slug)}/submit">'
        + "".join(f'<label>{lab}<input name="{n}" type="{t}"{" required" if r else ""}></label>' for n, lab, t, r in fields)
        + '<label class="hp">Site<input name="website_url" tabindex="-1" autocomplete="off"></label>'
        + ('<label class="c"><input type="checkbox" name="consent" value="1"> J\'accepte d\'être recontacté(e) et de '
           'recevoir des informations.</label>' if p.form.ask_consent else "")
        + f'<button>{e(p.button)}</button></form>')
    img = f'<img src="{e(p.image_url)}" alt="">' if p.image_url else ""
    note = f'<p class="ok">{e(message)}</p>' if message else (f'<p class="err">{e(error)}</p>' if error else "")
    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(p.title)}</title><style>
body{{margin:0;font-family:system-ui,sans-serif;color:#1f2937;line-height:1.5}}header{{background:{p.color};color:#fff;padding:48px 20px;text-align:center}}
header h1{{margin:0 0 8px;font-size:2rem}}main{{max-width:720px;margin:auto;padding:24px 20px}}img{{max-width:100%;border-radius:8px}}
form{{display:grid;gap:12px;margin:24px 0;padding:20px;border:1px solid #e5e7eb;border-radius:8px}}label{{display:grid;gap:4px;font-size:.9rem}}
input{{padding:10px;border:1px solid #d1d5db;border-radius:6px;font:inherit}}.c{{display:flex;gap:8px;align-items:start}}.hp{{position:absolute;left:-9999px}}
button{{background:{p.color};color:#fff;border:0;border-radius:6px;padding:12px;font-size:1rem;cursor:pointer}}.ok{{color:#047857;font-weight:600}}.err{{color:#b91c1c}}
</style></head><body><header><h1>{e(p.headline)}</h1><p>{e(p.subheadline)}</p></header><main>{img}{sections}{note}{form}</main></body></html>"""


def count_visit(p: Page) -> None:
    Page.objects.filter(pk=p.pk).update(visits=F("visits") + 1)


def submit(p: Page, data: dict, *, origin: str = "", ip=None):
    from modules.crm.services import submit_form
    data = dict(data)
    if p.campaign_id and p.campaign.code and not data.get("utm_campaign"):
        data["utm_campaign"] = p.campaign.code
    sub = submit_form(token=p.form.token, data=data, origin=origin, ip=ip)
    if not sub.rejected:
        Page.objects.filter(pk=p.pk).update(conversions=F("conversions") + 1)
    return sub
