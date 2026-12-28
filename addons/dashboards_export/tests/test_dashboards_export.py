import datetime as dt
import io

from addons.dashboards_export import services as s
from addons.dashboards_export.models import ExportSchedule
from modules.dashboards.services import boards
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from modules.dashboards.tests.conftest import org, test_indicators  # noqa: F401


def api_as(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c

MONDAY = dt.date(2026, 12, 21)


def _board(org):  # noqa: F811
    d = boards.create_dashboard(actor=org.boss, entity_id=org.ent.id, name="Pilotage")
    boards.add_widget(actor=org.boss, dashboard=d, indicator="test.backlog", shape="bar")
    boards.add_widget(actor=org.boss, dashboard=d, indicator="test.sales")
    return d


def test_pptx_has_a_slide_per_widget_and_chart(org):  # noqa: F811
    from pptx import Presentation
    deck = Presentation(io.BytesIO(s.pptx(_board(org), org.boss)))
    assert len(deck.slides) == 3
    assert any(sh.has_chart for sh in deck.slides[1].shapes)


def test_xlsx_respects_rights(org):  # noqa: F811
    from openpyxl import load_workbook
    d = _board(org)
    boards.share_dashboard(actor=org.boss, dashboard=d, visibility="entity")
    wb = load_workbook(io.BytesIO(s.xlsx(d, org.employee)))
    rows = list(wb["Synthèse"].iter_rows(min_row=4, values_only=True))
    assert rows[0][1] is None and rows[0][5] == "accès restreint" and rows[1][1] == 10


def test_download_and_schedule(org, mailoutbox):  # noqa: F811
    d = _board(org)
    r = api_as(org.boss).get(f"/api/v1/dashboards_export/{d.pk}/pptx")
    assert r.status_code == 200, r.content[:300]
    assert r["Content-Type"] == s.PPTX_MIME
    assert api_as(org.outsider).get(f"/api/v1/dashboards_export/{d.pk}/xlsx").status_code == 404
    ExportSchedule.objects.create(entity=org.ent, dashboard=d, format="xlsx", recipients="dg@minfi.cm")
    assert s.send_due(MONDAY + dt.timedelta(days=1)) == 0
    assert s.send_due(MONDAY) == 1 and mailoutbox[0].attachments[0][2] == s.XLSX_MIME
    assert s.send_due(MONDAY) == 0
