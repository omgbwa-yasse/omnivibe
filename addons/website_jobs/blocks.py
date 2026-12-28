"""Block « job_openings »: published openings of module Recrutement; « Postuler » opens the careers page of the
entity (/careers/<entity>/<number>), where the application is checked (deadline, consent, CV)."""

from django.utils import timezone

from modules.recruitment.models import Opening
from modules.website import blocks as B


def _card(o, eid) -> str:
    facts = " · ".join(x for x in [o.location, o.contract_kind, o.salary_shown] if x)
    deadline = f"<p><small>Date limite : {o.deadline:%d/%m/%Y}</small></p>" if o.deadline else ""
    return (
        f'<div class="card"><h3>{B.e(o.title)}</h3><p class="muted">{B.e(facts)}</p>{B.md(o.description[:500])}'
        f"{deadline}{B.button('Postuler', f'/careers/{eid}/{o.number}')}</div>"
    )


def render(d, ctx):
    eid = ctx["site"].entity_id
    qs = Opening.objects.filter(entity_id=eid, status="published").exclude(deadline__lt=timezone.localdate())
    if any(f.name == "internal" for f in Opening._meta.fields):
        qs = qs.filter(internal=False)
    items = list(qs.order_by("-id")[: int(d.get("count") or 20)])
    if not items:
        return B.heading(d) + f'<p class="muted">{B.e(d.get("empty") or "Aucune offre ouverte pour le moment.")}</p>'
    cards = "".join(_card(o, eid) for o in items)
    return (
        B.heading(d)
        + B.md(d.get("intro", ""))
        + f'<div class="grid g2">{cards}</div>'
        + B.button("Toutes nos offres", f"/careers/{eid}", "link")
    )


B.register(
    B.BlockType(
        "job_openings",
        "Offres d'emploi",
        {"title": "text", "intro": "rich", "count": "int", "empty": "text"},
        render,
        "Recrutement",
        addon="website_jobs",
        sample={"title": "Nous recrutons"},
    )
)
