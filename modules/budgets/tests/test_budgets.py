"""Module 29: vote circuit (RG01, RG02), execution (RG03), commitments (RG04, RG05, RG07), transfers (RG06)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.accounting import services as acc
from modules.budgets import services as svc
from modules.budgets.models import Budget, Commitment
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.events import bus

from .conftest import D, in_force


def test_rg02_submitter_cannot_vote_and_rejection_needs_reason(b):
    from modules.budgets import permissions as P
    from omni.testing import PositionFactory, UnitFactory, holder

    both = holder(PositionFactory(unit=UnitFactory(entity=b.entity)), P.VIEW, P.PREPARE, P.VOTE)
    svc.submit(actor=both, budget=b.budget)
    with pytest.raises(PermissionDenied):
        svc.vote(actor=both, budget=b.budget, approve=True)                         # SoD1
    with pytest.raises(ValidationError):
        svc.vote(actor=b.mayor, budget=b.budget, approve=False)
    assert svc.vote(actor=b.mayor, budget=b.budget, approve=True).status == Budget.Status.VOTED


def test_rg01_lines_locked_after_submission(b):
    svc.submit(actor=b.officer, budget=b.budget)
    with pytest.raises(InvalidTransition):
        svc.save_line(actor=b.officer, budget=b.budget, code="NEW", label="X", account_prefix="6", amount="1")
    with pytest.raises(ValidationError):
        svc.save_line(actor=b.officer, budget=svc.create_budget(actor=b.officer, entity_id=b.entity.id, name="B",
                                                                 year=2027),
                      code="", label="", account_prefix="6", amount="1")


def test_rg02_one_budget_in_force_per_year(b):
    in_force(b)
    other = svc.create_budget(actor=b.officer, entity_id=b.entity.id, name="Doublon", year=2026)
    svc.save_line(actor=b.officer, budget=other, code="X", label="X", account_prefix="6", amount="1")
    svc.submit(actor=b.officer, budget=other)
    with pytest.raises(ValidationError):
        svc.vote(actor=b.mayor, budget=other, approve=True)


def test_rg03_actual_read_from_posted_entries(b):
    in_force(b)
    acc.post_entry(actor=None, entity_id=b.entity.id, journal_code="AC", date=D, label="Loyer mars",
                   lines=[acc.LineIn(account="622", debit=Decimal("250000")),
                          acc.LineIn(account="401", credit=Decimal("250000"), partner_ref="F1", partner_name="SCI")])
    acc.post_entry(actor=None, entity_id=b.entity.id, journal_code="VT", date=D, label="Droits",
                   lines=[acc.LineIn(account="411", debit=Decimal("300000"), partner_ref="C1", partner_name="M"),
                          acc.LineIn(account="701", credit=Decimal("300000"))])
    rent, fees = svc.execution(b.rent), svc.execution(b.fees)
    assert rent["actual"] == 250000 and rent["available"] == 750000 and rent["rate"] == Decimal("25.0")
    assert fees["actual"] == 300000 and fees["rate"] == Decimal("15.0")


def test_rg04_control_modes(b):
    in_force(b)
    c = svc.commit(actor=b.officer, line=b.supplies, amount="600000", label="Commande papeterie")
    assert c.over_budget                                                            # default P01 = warn
    set_setting("budgets", "control.mode", "block", actor=b.mayor, target_id=b.entity.id)
    with pytest.raises(ValidationError):
        svc.commit(actor=b.officer, line=b.rent, amount="1000001", label="Trop")
    set_setting("budgets", "control.mode", "none", actor=b.mayor, target_id=b.entity.id)
    assert not svc.commit(actor=b.officer, line=b.rent, amount="2000000", label="Libre").over_budget


def test_rg04_commit_only_on_voted_expense_line_within_dates(b):
    with pytest.raises(ValidationError):
        svc.commit(actor=b.officer, line=b.rent, amount="1", label="Brouillon")
    in_force(b)
    with pytest.raises(ValidationError):
        svc.commit(actor=b.officer, line=b.fees, amount="1", label="Recette")
    with pytest.raises(ValidationError):
        svc.commit(actor=b.officer, line=b.rent, amount="1", label="Hors période", date=dt.date(2027, 1, 2))


def test_rg05_threshold_event_once(b, django_capture_on_commit_callbacks):
    in_force(b)
    seen = []
    bus.subscribe("budget.threshold_reached", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        svc.commit(actor=b.officer, line=b.rent, amount="500000", label="A")
        svc.commit(actor=b.officer, line=b.rent, amount="350000", label="B")         # 85 % ≥ 80
        svc.commit(actor=b.officer, line=b.rent, amount="50000", label="C")          # already above
    assert [p["line"] for p in seen] == ["LOY"]


def test_rg07_consume_release_and_idempotent_source(b):
    in_force(b)
    c = svc.commit(actor=b.officer, line=b.rent, amount="100000", label="Bail", source="purchases", source_ref="PO1")
    assert svc.commit(actor=b.officer, line=b.rent, amount="100000", label="Bail", source="purchases",
                      source_ref="PO1").pk == c.pk
    with pytest.raises(ValidationError):
        svc.release(actor=b.officer, commitment=c, reason="")
    svc.release(actor=b.officer, commitment=c, reason="Bail résilié")
    with pytest.raises(InvalidTransition):
        svc.consume(actor=b.officer, commitment=c)
    assert svc.execution(b.rent)["committed"] == 0


def test_rg06_transfer_sod_and_limits(b):
    in_force(b)
    with pytest.raises(ValidationError):
        svc.request_transfer(actor=b.officer, source=b.rent, target=b.fees, amount="1", reason="Recette")
    with pytest.raises(ValidationError):
        svc.request_transfer(actor=b.officer, source=b.rent, target=b.supplies, amount="1000001", reason="Trop")
    t = svc.request_transfer(actor=b.officer, source=b.rent, target=b.supplies, amount="200000", reason="Besoin")
    with pytest.raises(PermissionDenied):
        svc.decide_transfer(actor=b.officer, transfer=t, approve=True)
    svc.decide_transfer(actor=b.mayor, transfer=t, approve=True)
    assert svc.credit(b.rent) == 800000 and svc.credit(b.supplies) == 700000
    set_setting("budgets", "transfer.max_percent", 25, actor=b.mayor, target_id=b.entity.id)
    with pytest.raises(ValidationError):
        svc.request_transfer(actor=b.officer, source=b.rent, target=b.supplies, amount="100000", reason="Encore")


def test_f04_amending_budget_replaces_and_keeps_commitments(b):
    in_force(b)
    c = svc.commit(actor=b.officer, line=b.rent, amount="100000", label="Bail")
    t = svc.request_transfer(actor=b.officer, source=b.rent, target=b.supplies, amount="200000", reason="Besoin")
    svc.decide_transfer(actor=b.mayor, transfer=t, approve=True)
    amending = svc.create_amendment(actor=b.officer, budget=b.budget)
    rent2 = amending.lines.get(code="LOY")
    assert rent2.amount == 800000                                                   # starts from the current credit
    svc.save_line(actor=b.officer, budget=amending, code="LOY", label="Loyers", account_prefix="622",
                  amount="900000", line=rent2)
    svc.submit(actor=b.officer, budget=amending)
    svc.vote(actor=b.mayor, budget=amending, approve=True)
    b.budget.refresh_from_db()
    assert b.budget.status == Budget.Status.SUPERSEDED
    assert Commitment.objects.get(pk=c.pk).line_id == rent2.pk
    assert svc.check_available(b.entity.id, "6221", "1", D)["line"] == "LOY"


def test_rights_and_isolation(b):
    with pytest.raises(PermissionDenied):
        svc.save_line(actor=b.outsider, budget=b.budget, code="Z", label="Z", account_prefix="6", amount="1")
    with pytest.raises(PermissionDenied):
        svc.submit(actor=b.mayor, budget=b.budget)


def test_api_budget_detail_and_commit(b):
    from rest_framework.test import APIClient

    in_force(b)
    client = APIClient()
    client.force_authenticate(b.officer)
    r = client.post("/api/v1/budgets/commitments", {"entity_id": b.entity.id, "line_id": str(b.rent.pk),
                                                     "amount": "120000", "label": "Bail annexe",
                                                     "date": D.isoformat()}, format="json")
    assert r.status_code == 201, r.content
    r = client.get(f"/api/v1/budgets/{b.budget.pk}")
    data = r.json()
    rent = next(x for x in data["lines"] if x["code"] == "LOY")
    assert Decimal(rent["committed"]) == 120000 and Decimal(data["expense"]["credit"]) == 1500000
    outsider = APIClient()
    outsider.force_authenticate(b.outsider)
    assert outsider.get(f"/api/v1/budgets/{b.budget.pk}").status_code == 403
