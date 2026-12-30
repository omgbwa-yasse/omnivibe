"""Idempotent Excel templates (T11)."""
from modules.office.models import Template
from omni.vertical import seed

HEAD = {"b": True, "bg": "#dbeafe", "border": True}
MONEY = {"fmt": "#,##0", "border": True}
TOTAL = {"fmt": "#,##0", "b": True, "border": True}
TITLE = {"b": True, "size": 14}


def _row(cells: dict, r: int, values: list, style) -> None:
    for i, v in enumerate(values):
        if v is None:
            continue
        s = style[i] if isinstance(style, list) else style
        cells[f"{chr(65 + i)}{r}"] = {**({"f": v} if isinstance(v, str) and v.startswith("=") else {"v": v}), "s": s}


def _sheet(name: str, cells: dict, widths: dict, **more) -> dict:
    return {"sheets": [{"name": name, "rows": 200, "cols": 26, "cells": cells, "widths": widths, **more}]}


def budget() -> dict:
    c: dict = {"A1": {"v": "Budget", "s": TITLE}, "A2": {"v": "Période :"}}
    _row(c, 4, ["Poste", "Prévu", "Réalisé", "Écart", "Réalisé / prévu"], HEAD)
    text = {"border": True}
    style = [text, MONEY, MONEY, MONEY, {"fmt": "0%", "border": True}]
    for r, name in enumerate(["Produits", "Achats", "Personnel", "Transport", "Communication", "Divers"], 5):
        _row(c, r, [name, 0, 0, f"=C{r}-B{r}", f"=IF(B{r}=0,0,C{r}/B{r})"], style)
    _row(c, 11, ["Total des charges", "=SUM(B6:B10)", "=SUM(C6:C10)", "=C11-B11", "=IF(B11=0,0,C11/B11)"],
         [HEAD, TOTAL, TOTAL, TOTAL, {**TOTAL, "fmt": "0%"}])
    _row(c, 12, ["Résultat", "=B5-B11", "=C5-C11", "=C12-B12"], [HEAD, TOTAL, TOTAL, TOTAL])
    return _sheet("Budget", c, {"A": 190, "B": 120, "C": 120, "D": 120, "E": 130}, freeze={"rows": 4, "cols": 1})


def expenses() -> dict:
    c: dict = {}
    _row(c, 1, ["Date", "Libellé", "Catégorie", "Payé par", "Montant"], HEAD)
    date, text = {"fmt": "dd/mm/yyyy", "border": True}, {"border": True}
    for r in range(2, 31):
        for col, s in zip("ABCDE", [date, text, text, text, MONEY], strict=True):
            c[f"{col}{r}"] = {"s": s}
    c["G1"], c["H1"] = {"v": "Total", "s": HEAD}, {"f": "=SUM(E2:E1000)", "v": 0, "s": TOTAL}
    return _sheet("Dépenses", c, {"A": 95, "B": 260, "C": 140, "D": 140, "E": 110, "G": 80, "H": 120},
                  freeze={"rows": 1, "cols": 0}, filter={"row": 1, "hidden": {}})


def quote() -> dict:
    c: dict = {"A1": {"v": "Devis", "s": TITLE}, "A2": {"v": "Client :"}, "A3": {"v": "Date :"}}
    _row(c, 5, ["Désignation", "Quantité", "Prix unitaire", "Montant"], HEAD)
    for r in range(6, 14):
        _row(c, r, ["", 0, 0, f"=B{r}*C{r}"], [{"border": True}, {"border": True}, MONEY, MONEY])
    _row(c, 15, [None, None, "Total hors taxes", "=SUM(D6:D13)"], [None, None, HEAD, TOTAL])
    _row(c, 16, [None, 0, "Taxe", "=D15*B16"], [None, {"fmt": "0.00%"}, HEAD, TOTAL])
    _row(c, 17, [None, None, "Total à payer", "=D15+D16"], [None, None, HEAD, TOTAL])
    return _sheet("Devis", c, {"A": 300, "B": 90, "C": 140, "D": 140})


ROWS = [
    ("sheet-budget", "Budget", "Prévu, réalisé, écarts et résultat", 30, budget),
    ("sheet-expenses", "Suivi des dépenses", "Date, catégorie, montant, total et filtre", 31, expenses),
    ("sheet-quote", "Devis", "Quantités, prix, taxe et total", 32, quote),
]


def install(entity) -> int:
    return seed(Template, entity, [{"code": c, "name": n, "kind": "sheet", "description": d, "order": o,
                                    "content": make()} for c, n, d, o, make in ROWS])
