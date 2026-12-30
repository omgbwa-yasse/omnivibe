"""Add-on office_sheets: .xlsx round trip, .csv, Markdown tables, contents refused, templates."""
import datetime as dt
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill

from addons.office_sheets import book, defaults, xlsx_read, xlsx_write
from modules.office import services as s
from omni.vertical_testing import client, world

CONTENT = {"sheets": [
    {"name": "Ventes 2026", "rows": 200, "cols": 26, "widths": {"A": 180}, "heights": {"2": 40}, "merges": ["A6:B6"],
     "freeze": {"rows": 1, "cols": 1}, "filter": {"row": 1, "hidden": {"A": ["Kribi"]}},
     "charts": [{"id": "c1", "type": "bar", "title": "Ventes", "range": "A1:B4",
                 "x": 400, "y": 50, "w": 420, "h": 260}],
     "cells": {"A1": {"v": "Ville", "s": {"b": True, "bg": "#dbeafe"}}, "B1": {"v": "Ventes", "s": {"b": True}},
               "A2": {"v": "Douala"}, "B2": {"v": 1500, "s": {"fmt": '#,##0 "FCFA"'}},
               "A3": {"v": "Kribi"}, "B3": {"v": 12.5}, "A4": {"v": "=pas une formule"}, "B4": {"v": True},
               "B5": {"f": "=SUM(B2:B3)", "v": 1512.5}, "A6": {"v": "Fusion", "s": {"align": "center"}},
               "C2": {"v": 46381, "s": {"fmt": "dd/mm/yyyy"}}, "C3": {"f": '=TEXTJOIN("CONCAT(",TRUE,A2:A3)', "v": "x"},
               "D2": {"v": "0612", "s": {"size": 14, "color": "#b91c1c", "wrap": True, "border": True}}}},
    {"name": "Vide", "rows": 200, "cols": 26, "cells": {}}]}


def test_round_trip_keeps_values_formulas_styles_and_layout():
    data = xlsx_write.dump(CONTENT, None, "T")
    out = xlsx_read.load(data, None)
    a, b = CONTENT["sheets"][0], out["sheets"][0]
    assert [x["name"] for x in out["sheets"]] == ["Ventes 2026", "Vide"]
    for k, cell in a["cells"].items():
        assert b["cells"][k].get("v") == cell.get("v") and b["cells"][k].get("f") == cell.get("f"), k
        assert (b["cells"][k].get("s") or {}) == (cell.get("s") or {}), k
    assert b["merges"] == ["A6:B6"] and b["freeze"] == {"rows": 1, "cols": 1} and b["filter"]["row"] == 1
    assert b["widths"]["A"] == 180 and b["heights"]["2"] == 40
    assert (b["charts"][0]["type"], b["charts"][0]["range"], b["charts"][0]["title"]) == ("bar", "A1:B4", "Ventes")
    raw = load_workbook(io.BytesIO(data))["Ventes 2026"]
    assert raw["C3"].value == '=_xlfn.TEXTJOIN("CONCAT(",TRUE,A2:A3)'
    assert raw.row_dimensions[3].hidden                   # Kribi, filtered
    # Previews and phones read the computed value without computing it.
    assert load_workbook(io.BytesIO(data), data_only=True)["Ventes 2026"]["B5"].value == 1512.5


def test_file_made_elsewhere():
    wb = Workbook()
    ws = wb.active
    ws.append(["Mois", "Montant"])
    ws.append([dt.date(2026, 1, 31), 10])
    ws["A1"].font = Font(b=True, color="FF0000")
    ws["B1"].fill = PatternFill("solid", fgColor="FFFF00")
    ws["C5"] = "=B2*2"
    chart = BarChart()
    chart.add_data(Reference(ws, min_col=2, min_row=1, max_row=2), titles_from_data=True)
    ws.add_chart(chart, "E2")
    out = io.BytesIO()
    wb.save(out)
    sheet = xlsx_read.load(out.getvalue(), None)["sheets"][0]
    assert sheet["cells"]["A2"] == {"v": 46053, "s": {"fmt": "yyyy-mm-dd"}}
    assert sheet["cells"]["A1"]["s"] == {"b": True, "color": "#ff0000"}
    assert sheet["cells"]["B1"]["s"] == {"bg": "#ffff00"}
    assert sheet["cells"]["C5"] == {"f": "=B2*2"} and sheet["charts"][0]["range"] == "B1:B2"
    book.validate({"sheets": [sheet]})


def test_csv_and_markdown():
    raw = 'Nom;Montant;Code\nÉlan;1 250,5;007\n=HYPERLINK("x");15%;31/12/2026\n'
    sheet = xlsx_read.load_csv(raw.encode("cp1252"), None)["sheets"][0]
    c = sheet["cells"]
    assert (c["B2"]["v"], c["C2"]["v"], c["B3"]["v"], c["C3"]["v"]) == (1250.5, "007", 0.15, 46387)
    assert "f" not in c["A3"]                             # a received file never brings a live formula
    assert xlsx_write.dump_csv({"sheets": [sheet]}, None, "").decode("utf-8-sig").splitlines()[1] == "Élan;1250,5;007"
    md = book.from_markdown("## Prévu\n| Poste | Montant |\n|---|---|\n| **Eau** | 100 |\n| Total | =SUM(B2:B2) |\n"
                            "## Prévu\n| a |\n|--|\n| 1 |")
    assert [x["name"] for x in md["sheets"]] == ["Prévu", "Prévu 2"]
    assert md["sheets"][0]["cells"]["B3"] == {"f": "=SUM(B2:B2)"} and md["sheets"][0]["cells"]["A1"]["s"] == {"b": True}
    assert "Eau\t100" in book.to_text(md)


@pytest.mark.parametrize("bad", [
    {}, {"sheets": []}, {"sheets": [{"name": "F", "cells": {"A0": {"v": 1}}}]},
    {"sheets": [{"name": "F", "cells": {"A1": {"v": {"x": 1}}}}]},
    {"sheets": [{"name": "F", "cells": {"A1": {"v": 1, "s": {"bg": "url(https://x)"}}}}]}])
def test_unusable_contents_are_refused(bad):
    with pytest.raises(ValueError):
        book.validate(bad)


@pytest.mark.django_db
def test_import_edit_export_through_the_office():
    w = world("office", "office_sheets")
    user = w.manager
    d = s.receive(actor=user, entity_id=w.a.pk,
                  file=SimpleUploadedFile("ventes.xlsx", xlsx_write.dump(CONTENT, None, "T")))
    assert (d.kind, d.name) == ("sheet", "ventes") and "Douala" in d.text
    api = client(user)
    assert api.get(f"/api/v1/office/doc/{d.pk}/export/xlsx").status_code == 200
    assert "Ville;Ventes" in api.get(f"/api/v1/office/doc/{d.pk}/export/csv").content.decode("utf-8-sig")


@pytest.mark.django_db
def test_defaults_are_idempotent_and_valid():
    w = world("office", "office_sheets")
    defaults.install(w.a)
    assert defaults.install(w.a) == 0
    for _c, _n, _d, _o, make in defaults.ROWS:
        content = make()
        book.validate(content)
        assert xlsx_read.load(xlsx_write.dump(content, None, "T"), None)["sheets"]


def test_round_trip_of_rules_groups_notes_and_names():
    sheet = {"name": "Suivi", "rows": 200, "cols": 26, "color": "#1d4ed8", "plain": True,
             "hide": {"rows": [9], "cols": ["F"]},
             "groups": [{"id": "g", "axis": "r", "range": "A4:A6", "closed": True}],
             "cf": [{"id": "1", "range": "B2:B9", "kind": "gt", "a": "100", "bg": "#dcf5e3", "bold": True},
                    {"id": "2", "range": "A2:A9", "kind": "text", "a": "Dou", "color": "#b91c1c"},
                    {"id": "3", "range": "B2:B9", "kind": "scale", "a": "#ffffff", "b": "#57bb8a"},
                    {"id": "4", "range": "A2:B9", "kind": "formula", "a": "=$B2>5", "bg": "#fdf6c3"},
                    {"id": "5", "range": "A2:A9", "kind": "dup", "bg": "#fde2e2"}],
             "dv": [{"id": "1", "range": "C2:C9", "kind": "list", "list": ["Oui", "Non"], "strict": True},
                    {"id": "2", "range": "D2:D9", "kind": "check", "strict": True},
                    {"id": "3", "range": "B2:B9", "kind": "number", "a": 0, "b": 500, "help": "De 0 à 500"}],
             "bands": [{"id": "b", "range": "A1:D9", "color": "#0f766e"}],
             "charts": [{"id": "c", "type": t, "title": t, "range": "A1:B4", "x": 400, "y": 50 + 300 * i, "w": 420,
                         "h": 260} for i, t in enumerate(("stack", "hbar", "donut"))],
             "cells": {"A1": {"v": "Ville"}, "B1": {"v": "Montant"}, "A2": {"v": "Douala", "n": "À revoir"},
                       "B2": {"v": 150, "s": {"border": "tb", "bs": "thick", "bc": "#b91c1c", "rot": 45, "va": "top"}},
                       "B3": {"v": 3, "s": {"rot": -90, "font": "Georgia"}}, "A3": {"v": "Kribi"}}}
    content = {"sheets": [{**book.blank_sheet("Cachée"), "hidden": True}, sheet], "names": {"Montants": "Suivi!B2:B9"}}
    book.validate(content)
    out = xlsx_read.load(xlsx_write.dump(content, None, "T"), None)
    book.validate(out)
    hidden, back = out["sheets"]
    assert hidden["hidden"] and out["names"] == content["names"]
    for k in ("color", "plain", "hide"):
        assert back[k] == sheet[k], k
    assert {k: v for k, v in back["groups"][0].items() if k != "id"} == {"axis": "r", "range": "A4:A6", "closed": True}

    def bare(items):
        return [{k: v for k, v in x.items() if k != "id"} for x in items]
    read = bare(back["cf"])
    assert [x for x in bare(sheet["cf"]) if x not in read] == [], read  # the stripes come back as formulas
    assert all(x in bare(back["dv"]) for x in bare(sheet["dv"]))
    assert [c["type"] for c in back["charts"]] == ["stack", "hbar", "donut"]
    assert back["cells"]["A2"]["n"] == "À revoir"
    assert back["cells"]["B2"]["s"] == sheet["cells"]["B2"]["s"]
    assert back["cells"]["B3"]["s"] == sheet["cells"]["B3"]["s"]


@pytest.mark.parametrize("bad", [
    {"cf": [{"id": "1", "range": "A1:B", "kind": "gt"}]}, {"cf": [{"id": "1", "range": "A1", "kind": "x"}]},
    {"dv": [{"id": "1", "range": "A1", "kind": "list", "list": [{}]}]}, {"color": "red"},
    {"bands": [{"id": "1", "range": "A1", "color": "url(x)"}]}])
def test_unusable_rules_are_refused(bad):
    with pytest.raises(ValueError):
        book.validate({"sheets": [{**book.blank_sheet(), **bad}]})
