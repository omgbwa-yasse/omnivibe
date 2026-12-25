"""PMO add-ons: risks & issues, portfolio health and workload, project requests."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from addons.projects_intake import services as intake
from addons.projects_portfolio import services as pf
from addons.projects_portfolio.models import Portfolio
from addons.projects_raid import services as raid
from modules.projects.models import BudgetEntry, Milestone
from modules.projects.tests.conftest import office  # noqa: F401
from omni.vertical_testing import client as api_as

TODAY = dt.date(2026, 12, 24)


def test_health_green_then_red_with_reasons(office):  # noqa: F811
    p = office.make(start_date=dt.date(2026, 12, 1), end_date=dt.date(2027, 6, 30), budget_amount=1_000_000)
    assert pf.health(p, TODAY)["level"] == "green"
    Milestone.objects.create(project=p, name="Études", due_date=dt.date(2026, 12, 15), order=1)
    BudgetEntry.objects.create(
        project=p, incurred_on=TODAY, label="Avance", amount=Decimal("1200000"), entered_by=office.chief
    )
    h = pf.health(p, TODAY)
    assert h["level"] == "red" and any("Budget dépassé" in r for r in h["reasons"])
    assert any("jalon" in r for r in h["reasons"])


def test_critical_risk_makes_project_red(office):  # noqa: F811
    p = office.make(start_date=dt.date(2026, 12, 1), end_date=dt.date(2027, 6, 30))
    with pytest.raises(ValidationError):
        raid.save(user=office.chief, project=p, title="", probability=9)
    raid.save(user=office.chief, project=p, title="Retard du fournisseur", probability=4, impact=4)
    assert raid.exposure(p) == {"open": 1, "critical": 1, "issues": 0}
    assert pf.health(p, TODAY)["level"] == "red"
    body = api_as(office.chief).get(f"/api/v1/projects_raid/projects/{p.pk}/items").json()
    assert body["data"][0]["critical"] is True and body["data"][0]["score"] == 16


def test_dashboard_by_portfolio_and_workload(office):  # noqa: F811
    a = office.make(name="Marché central")
    office.make(name="Éclairage public")
    f = Portfolio.objects.create(entity=office.hall, name="Infrastructures")
    f.projects.add(a)
    body = (
        api_as(office.chief)
        .get(f"/api/v1/projects_portfolio/dashboard?entity={office.hall.pk}&portfolio={f.pk}")
        .json()
    )
    assert [r["name"] for r in body["projects"]] == ["Marché central"] and body["total"] == 1
    assert (
        api_as(office.outsider).get(f"/api/v1/projects_portfolio/dashboard?entity={office.hall.pk}").status_code == 403
    )


def test_request_scored_then_approved_creates_project(office):  # noqa: F811
    r = intake.submit(
        user=office.agent,
        entity_id=office.hall.pk,
        title="Numériser l'état civil",
        need="Registres abîmés",
        estimated_budget="5000000",
    )
    with pytest.raises(ValidationError):
        intake.decide(user=office.chief, request=r, approve=True)  # not scored yet
    intake.score(user=office.chief, request=r, value=5, urgency=4, alignment=5, risk=3)
    r = intake.decide(user=office.chief, request=r, approve=True)
    assert r.status == "approved" and r.project.status == "draft" and r.project.budget_amount == Decimal("5000000")
    mine = api_as(office.agent).get(f"/api/v1/projects_intake/requests?entity={office.hall.pk}").json()
    assert mine["can_decide"] is False and [x["title"] for x in mine["data"]] == ["Numériser l'état civil"]
