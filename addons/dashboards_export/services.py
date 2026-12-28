"""Dashboards exported as PowerPoint or Excel, on demand or sent on a schedule (the PDF is module 37's own).

The figures come from module 37 only (render_dashboard), computed with the rights of the reader — or of the
dashboard's owner for a scheduled sending, as the module does for its PDF: an export never shows more than the
screen.

RG01 — one slide (one sheet line) per widget: value, comparison, series as a native chart that stays editable.
RG02 — a widget the reader may not see, or in error, is exported as « — » with its reason.
RG03 — a schedule is sent at most once per period; a failure is retried at the next run.
"""
from __future__ import annotations

import datetime as dt
import io
import logging

from django.core.mail import EmailMessage
from django.http import HttpResponse, JsonResponse
from django.utils import timezone

from modules.dashboards.models import Dashboard
from modules.dashboards.services.render import render_dashboard
from modules.dashboards.services.reports import _emails, _fmt
from omni.sector import RuleError

from .models import ExportSchedule

log = logging.getLogger(__name__)
REASON = {"restricted": "accès restreint", "unknown": "module retiré", "error": "calcul en échec"}
PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _widgets(d: Dashboard, user, today: dt.date):
    return render_dashboard(d, user, today)


def pptx(d: Dashboard, user, today: dt.date | None = None) -> bytes:
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches, Pt

    today = today or timezone.localdate()
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    first = deck.slides.add_slide(deck.slide_layouts[0])
    first.shapes.title.text = d.name
    first.placeholders[1].text = f"Situation au {today:%d/%m/%Y}"
    for w in _widgets(d, user, today):
        slide = deck.slides.add_slide(deck.slide_layouts[5])
        slide.shapes.title.text = str(w["label"] or w["indicator"])
        box = slide.shapes.add_textbox(Inches(0.7), Inches(1.6), Inches(5), Inches(2)).text_frame
        if w["status"] != "ok":
            box.text = f"— ({REASON.get(w['status'], w['status'])})"
            continue
        box.text = _fmt(w["value"], w["unit"])
        box.paragraphs[0].runs[0].font.size = Pt(48)
        box.paragraphs[0].runs[0].font.bold = True
        if w["previous"] is not None:
            p = box.add_paragraph()
            p.text = f"Période précédente : {_fmt(w['previous'], w['unit'])}"
            p.runs[0].font.size = Pt(16)
        series = [(str(k), float(v or 0)) for k, v in (w["series"] or [])][:24]
        if series:
            data = CategoryChartData()
            data.categories = [k for k, _ in series]
            data.add_series(str(w["label"] or ""), [v for _, v in series])
            kind = XL_CHART_TYPE.LINE if w["shape"] == "line" else XL_CHART_TYPE.COLUMN_CLUSTERED
            slide.shapes.add_chart(kind, Inches(5.8), Inches(1.5), Inches(7), Inches(5.3), data)
        elif w["rows"]:
            rows = w["rows"][:15]
            cols = list(rows[0].keys())[:6]
            table = slide.shapes.add_table(len(rows) + 1, len(cols), Inches(5.8), Inches(1.5), Inches(7),
                                           Inches(0.4 * (len(rows) + 1))).table
            for j, c in enumerate(cols):
                table.cell(0, j).text = str(c)
                for i, r in enumerate(rows, 1):
                    table.cell(i, j).text = str(r.get(c, ""))
    buf = io.BytesIO()
    deck.save(buf)
    return buf.getvalue()


def xlsx(d: Dashboard, user, today: dt.date | None = None) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    today = today or timezone.localdate()
    wb = Workbook()
    ws = wb.active
    ws.title = "Synthèse"
    ws.append([d.name, f"Situation au {today:%d/%m/%Y}"])
    ws.append([])
    ws.append(["Indicateur", "Valeur", "Période précédente", "Unité", "Période", "État"])
    for c in ws[3]:
        c.font = Font(bold=True)
    for n, w in enumerate(_widgets(d, user, today), 1):
        ok = w["status"] == "ok"
        ws.append([str(w["label"] or w["indicator"]), float(w["value"]) if ok and w["value"] is not None else None,
                   float(w["previous"]) if ok and w["previous"] is not None else None, w["unit"] or "", w["period"],
                   "ok" if ok else REASON.get(w["status"], w["status"])])
        if ok and (w["series"] or w["rows"]):
            sheet = wb.create_sheet(f"{n}. {str(w['label'] or '')}"[:31].replace("/", "-").replace(":", " "))
            if w["series"]:
                sheet.append(["Libellé", "Valeur"])
                for k, v in w["series"]:
                    sheet.append([str(k), float(v) if v is not None else None])
            else:
                cols = list(w["rows"][0].keys())
                sheet.append(cols)
                for r in w["rows"]:
                    sheet.append([r.get(c) for c in cols])
    for col, width in zip("ABCDEF", (40, 16, 18, 10, 10, 16), strict=True):
        ws.column_dimensions[col].width = width
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


MAKERS = {"pptx": (pptx, PPTX_MIME), "xlsx": (xlsx, XLSX_MIME)}


def export_view(request, pk, fmt: str):
    from modules.dashboards.selectors import can_see
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    d = Dashboard.objects.filter(pk=pk).first()
    if d is None or fmt not in MAKERS or not can_see(request.user, d):
        return JsonResponse({"message": "Not found"}, status=404)
    make, mime = MAKERS[fmt]
    resp = HttpResponse(make(d, request.user), content_type=mime)
    resp["Content-Disposition"] = f'attachment; filename="{d.name[:60]}.{fmt}"'
    return resp


def due(s: ExportSchedule, today: dt.date) -> bool:
    if s.last_sent == today:
        return False
    return (s.frequency == "weekly" and today.weekday() == 0) or (s.frequency == "monthly" and today.day == 1)


def send_due(today: dt.date | None = None) -> int:
    today = today or timezone.localdate()
    sent = 0
    for s in ExportSchedule.objects.filter(is_active=True, dashboard__archived_at__isnull=True).select_related(
            "dashboard__owner"):
        if not due(s, today):
            continue
        d = s.dashboard
        make, mime = MAKERS[s.format]
        try:
            msg = EmailMessage(subject=f"{d.name} — {today:%d/%m/%Y}", to=_emails(s.recipients),
                               body=f"Veuillez trouver ci-joint le tableau de bord « {d.name} ».")
            msg.attach(f"{d.name}.{s.format}", make(d, d.owner, today), mime)
            msg.send()
        except Exception:  # noqa: BLE001 — RG03
            log.exception("dashboards_export %s", s.pk)
            continue
        ExportSchedule.objects.filter(pk=s.pk).update(last_sent=today)
        sent += 1
    return sent


def validate(s: ExportSchedule) -> None:
    try:
        _emails(s.recipients)
    except Exception as e:  # noqa: BLE001
        raise RuleError("RG03", str(getattr(e, "messages", [e])[0]), field="recipients") from None
    if not s.recipients.strip():
        raise RuleError("RG03", "Indiquez au moins un destinataire.", field="recipients")


def send_now(obj: ExportSchedule, *, actor=None, **body) -> dict:
    ExportSchedule.objects.filter(pk=obj.pk).update(last_sent=None)
    obj.refresh_from_db()
    make, mime = MAKERS[obj.format]
    d = obj.dashboard
    msg = EmailMessage(subject=d.name, to=_emails(obj.recipients), body=f"Tableau de bord « {d.name} ».")
    msg.attach(f"{d.name}.{obj.format}", make(d, d.owner), mime)
    msg.send()
    ExportSchedule.objects.filter(pk=obj.pk).update(last_sent=timezone.localdate())
    return {"sent": True}


def register() -> None:
    from django.db.models.signals import pre_save
    pre_save.connect(lambda sender, instance, **kw: validate(instance), sender=ExportSchedule,
                     dispatch_uid="dashboards_export_validate", weak=False)
