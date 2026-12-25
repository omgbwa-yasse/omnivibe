"""R01 — the risk register (document unique) as PDF, drawn with the core PDF writer (module 121)."""
from __future__ import annotations

from django.utils import timezone

from modules.documents.pdf import A4, PdfDocument, wrap

from .settings import as_int

M = 36
COLS = [("Unité de travail", 110), ("Danger et risque", 140), ("G×P", 34), ("Mesures existantes", 130),
        ("Résid.", 34), ("Actions", 30), ("Réévaluer", 45)]
SIZE = 7


def register_pdf(entity, rows: list[dict], site_name: str = "") -> bytes:
    doc = PdfDocument(title=f"Document unique — {entity.name}")
    threshold = as_int("risk.high_threshold", entity.pk)
    state = {"page": None, "y": 0, "n": 0}

    def header(first: bool) -> None:
        state["n"] += 1
        page = doc.new_page()
        y = A4[1] - M
        page.text(M, y, f"{entity.name} — Document unique d'évaluation des risques", 12, bold=True)
        page.text(A4[0] - M - 40, y, f"Page {state['n']}", 7)
        y -= 14
        page.text(M, y, f"{site_name or 'Tous les sites'} · édité le {timezone.localdate():%d/%m/%Y} · "
                        f"risque élevé si G×P ≥ {threshold} (G et P de 1 à 4)", 8)
        y -= 18
        x = M
        for label, w in COLS:
            page.text(x, y, label, SIZE, bold=True)
            x += w + 4
        y -= 4
        page.line(M, y, A4[0] - M, y)
        state["page"], state["y"] = page, y - 10

    header(True)
    site = None
    for r in rows:
        if r["site"] != site:
            site = r["site"]
            if state["y"] < M + 40:
                header(False)
            state["page"].text(M, state["y"], site, 9, bold=True)
            state["y"] -= 13
        cells = [
            wrap(f"{r['activity']}" + (f" ({r['zone']})" if r["zone"] else "") + f" — {r['category']},"
                 f" {r['exposed']} exposé(s)", COLS[0][1], SIZE),
            wrap(r["description"], COLS[1][1], SIZE),
            [f"{r['severity']}×{r['probability']}={r['score']}" + (" !" if r["score"] >= threshold else "")],
            wrap(r["existing_measures"] or "—", COLS[3][1], SIZE),
            [str(r["residual_score"] or "—")],
            [str(r["open_actions"])],
            [f"{r['review_due']:%d/%m/%Y}"],
        ]
        height = max(len(c) for c in cells) * (SIZE + 2)
        if state["y"] - height < M:
            header(False)
        x, y = M, state["y"]
        for (_label, w), lines in zip(COLS, cells, strict=True):
            for i, line in enumerate(lines):
                state["page"].text(x, y - i * (SIZE + 2), line, SIZE, bold=lines is cells[2] and r["high"])
            x += w + 4
        state["y"] = y - height - 4
        state["page"].line(M, state["y"] + 2, A4[0] - M, state["y"] + 2, 0.2)
    if not rows:
        state["page"].text(M, state["y"], "Aucun risque évalué.", 9)
    y = state["y"] - 16
    if y < M:
        header(False)
        y = state["y"]
    state["page"].text(M, y, f"{len(rows)} risque(s), dont {sum(1 for r in rows if r['high'])} élevé(s). "
                             "« ! » : risque brut élevé ; Résid. : risque après mesures.", 7)
    return doc.render()
