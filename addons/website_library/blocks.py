"""Block « library_catalog »: search of the public catalogue (OPAC, module Bibliothèque): title, author, subjects,
ISBN; shows the copies available and their call numbers. Read-only, no personal data."""

from modules.library.services import opac_search
from modules.website import blocks as B


def _row(r) -> str:
    return (
        f"<tr><td><strong>{B.e(r['title'])}</strong><br><small>{B.e(r['author'])} {B.e(r['year'] or '')}</small>"
        f"</td><td>{B.e(', '.join(r['call_numbers']))}</td><td>{r['available']} / {r['items']}</td></tr>"
    )


def render(d, ctx):
    q = (ctx["request"].GET.get("q") or "").strip()[:100]
    form = (
        f'<form class="omni-form" method="get" action="{ctx["base"]}{B.e(ctx["path"])}">'
        + B.field("q", "Titre, auteur, sujet ou ISBN", value=q)
        + '<button type="submit">Rechercher</button></form>'
    )
    out = B.heading(d) + B.md(d.get("intro", "")) + form
    if not q:
        return out
    rows = opac_search(entity_id=ctx["site"].entity_id, q=q, limit=int(d.get("count") or 30))
    if not rows:
        return out + '<p class="muted">Aucun document trouvé.</p>'
    return out + (
        '<table class="omni"><thead><tr><th>Document</th><th>Cote</th><th>Disponibles</th></tr></thead>'
        f"<tbody>{''.join(_row(r) for r in rows)}</tbody></table>"
    )


B.register(
    B.BlockType(
        "library_catalog",
        "Catalogue de la bibliothèque",
        {"title": "text", "intro": "rich", "count": "int"},
        render,
        "Bibliothèque",
        addon="website_library",
        sample={"title": "Rechercher dans le catalogue"},
    )
)


STATUS = {"available": "En rayon", "on_loan": "Prêté", "on_hold": "Réservé", "repair": "En réparation"}


def record(d, ctx):
    """Notice (OPAC): the published record of ?record=<id> with its copies, status and call numbers."""
    from modules.library.models import Record

    rid = ctx["request"].GET.get("record") or d.get("record_id")
    r = Record.objects.filter(
        entity_id=ctx["site"].entity_id,
        pk=int(rid) if str(rid or "").isdigit() else 0,
        published=True,
        archived_at__isnull=True,
    ).first()
    if r is None:
        return "" if d.get("hide_empty", True) else '<p class="muted">Choisissez un document dans le catalogue.</p>'
    facts = [
        ("Auteur", r.author),
        ("Éditeur", r.publisher),
        ("Année", r.year),
        ("ISBN", r.isbn),
        ("Sujets", r.subjects),
        ("Type", DOC_TYPES.get(r.doc_type, r.get_doc_type_display())),
    ]
    dl = "".join(f"<dt>{k}</dt><dd>{B.e(v)}</dd>" for k, v in facts if v)
    items = r.items.exclude(status__in=["withdrawn", "lost"])
    where = any(i.location for i in items)  # a column nobody filled in is noise
    rows = "".join(
        f"<tr><td>{B.e(i.call_number)}</td>{f'<td>{B.e(i.location)}</td>' if where else ''}"
        f"<td>{STATUS.get(i.status, i.status)}</td></tr>"
        for i in items
    )
    head = "<th>Cote</th>" + ("<th>Localisation</th>" if where else "") + "<th>Disponibilité</th>"
    table = (
        (
            f'<table class="omni"><thead><tr>{head}</tr></thead>'
            f"<tbody>{rows}</tbody></table>"
        )
        if rows
        else '<p class="muted">Aucun exemplaire.</p>'
    )
    return f'<article class="card"><h2>{B.e(r.title)}</h2><dl class="notice">{dl}</dl>{table}</article>'


DOC_TYPES = {"book": "Livre", "serial": "Périodique", "av": "Audiovisuel", "map": "Carte", "thesis": "Thèse",
             "ebook": "Livre numérique"}


def records(d, ctx):
    """Liste de notices: the latest published records (new acquisitions), optionally of one type or subject."""
    from modules.library.models import Record

    qs = Record.objects.filter(entity_id=ctx["site"].entity_id, published=True, archived_at__isnull=True)
    if d.get("doc_type"):
        qs = qs.filter(doc_type=d["doc_type"])
    if d.get("subject"):
        qs = qs.filter(subjects__icontains=d["subject"])
    items = list(qs.order_by("-id")[: int(d.get("count") or 10)])
    if not items:
        return B.heading(d) + '<p class="muted">Aucune notice.</p>'
    link = d.get("catalog_link") or ""
    lis = "".join(
        f'<li><a href="{B.e(link)}?record={r.pk}"><strong>{B.e(r.title)}</strong></a>'
        f"<br><small>{B.e(r.author)} {B.e(r.year)}</small></li>"
        for r in items
    )
    return B.heading(d) + f'<ul class="search-hits">{lis}</ul>'


B.register(
    B.BlockType(
        "library_record",
        "Notice (OPAC)",
        {"record_id": "int", "hide_empty": "bool"},
        record,
        "Bibliothèque",
        addon="website_library",
        description="Affiche la notice choisie dans le catalogue (?record=…), avec ses exemplaires.",
    )
)
B.register(
    B.BlockType(
        "library_records",
        "Liste de notices (nouveautés)",
        {
            "title": "text",
            "count": "int",
            "doc_type": ("", "book", "serial", "av", "map", "thesis", "ebook"),
            "subject": "text",
            "catalog_link": "url",
        },
        records,
        "Bibliothèque",
        addon="website_library",
        sample={"title": "Nouveautés", "catalog_link": "/catalogue"},
    )
)
