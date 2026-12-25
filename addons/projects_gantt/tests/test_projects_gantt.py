"""Add-on projects_gantt: RG01–RG04."""
import datetime as dt

import pytest
from django.core.exceptions import ValidationError

from addons.projects_gantt import services as s
from addons.projects_gantt.models import Schedule
from modules.projects.services import project as svc
from modules.projects.tests.conftest import office  # noqa: F401 — fixture
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db
D = dt.date


@pytest.fixture
def g(office):  # noqa: F811
    p = office.make()
    g = office
    g.p = p
    g.a = svc.create_task(project=p, actor=office.chief, title="Terrassement", due_on=D(2026, 2, 1))
    g.b = svc.create_task(project=p, actor=office.chief, title="Fondations")
    g.c = svc.create_task(project=p, actor=office.chief, title="Clôture")
    s.set_schedule(actor=office.chief, link=g.a, start_on=D(2026, 1, 5), end_on=D(2026, 1, 20))
    s.set_schedule(actor=office.chief, link=g.b, start_on=D(2026, 1, 10), end_on=D(2026, 2, 10))
    s.set_schedule(actor=office.chief, link=g.c, start_on=D(2026, 1, 5), end_on=D(2026, 1, 9))
    return g


def sched(link):
    return Schedule.objects.get(link=link)


def test_rg03_dependency_pushes_successor_keeping_duration(g):
    s.add_dependency(actor=g.chief, predecessor=g.a, successor=g.b, lag_days=2)
    b = sched(g.b)
    assert b.start_on == D(2026, 1, 23) and b.end_on == D(2026, 2, 23)       # 31 days kept
    s.set_schedule(actor=g.chief, link=g.a, start_on=D(2026, 1, 5), end_on=D(2026, 1, 30))   # slip
    assert sched(g.b).start_on == D(2026, 2, 2)
    s.set_schedule(actor=g.chief, link=g.a, start_on=D(2026, 1, 5), end_on=D(2026, 1, 10))   # earlier: not pulled
    assert sched(g.b).start_on == D(2026, 2, 2)


def test_rg02_no_loop_same_project_no_self(g):
    s.add_dependency(actor=g.chief, predecessor=g.a, successor=g.b)
    s.add_dependency(actor=g.chief, predecessor=g.b, successor=g.c)
    with pytest.raises(ValidationError):
        s.add_dependency(actor=g.chief, predecessor=g.c, successor=g.a)
    with pytest.raises(ValidationError):
        s.add_dependency(actor=g.chief, predecessor=g.a, successor=g.a)
    with pytest.raises(ValidationError):
        s.add_dependency(actor=g.chief, predecessor=g.a, successor=g.b)
    other = g.make(name="Autre projet")
    x = svc.create_task(project=other, actor=g.chief, title="Ailleurs")
    with pytest.raises(ValidationError):
        s.add_dependency(actor=g.chief, predecessor=g.a, successor=x)


def test_rg01_rg04_dates_rights_and_critical_path(g):
    with pytest.raises(ValidationError):
        s.set_schedule(actor=g.chief, link=g.c, start_on=D(2026, 1, 9), end_on=D(2026, 1, 5))
    with pytest.raises(PermissionDenied):
        s.set_schedule(actor=g.agent, link=g.c, start_on=D(2026, 1, 5), end_on=D(2026, 1, 6))
    s.add_dependency(actor=g.chief, predecessor=g.a, successor=g.b)
    data = s.chart(g.p)
    crit = {t["title"]: t["critical"] for t in data["tasks"]}
    assert crit == {"Terrassement": True, "Fondations": True, "Clôture": False}
    assert data["project"]["planned_end"] == "2026-02-21"


def test_api(g):
    api = client(g.chief)
    r = api.get(f"/api/v1/projects_gantt/projects/{g.p.pk}")
    assert r.status_code == 200 and len(r.json()["tasks"]) == 3 and r.json()["can_change"]
    r = api.post("/api/v1/projects_gantt/dependencies", {"predecessor": g.a.pk, "successor": g.c.pk},
                 format="json")
    assert r.status_code == 200 and len(r.json()["dependencies"]) == 1
    dep = r.json()["dependencies"][0]["id"]
    r = api.post(f"/api/v1/projects_gantt/links/{g.c.pk}/schedule", {"start_on": "2026-01-01",
                                                                     "end_on": "2025-12-01"}, format="json")
    assert r.status_code == 422
    assert api.post(f"/api/v1/projects_gantt/dependencies/{dep}/delete").json()["dependencies"] == []
    assert client(g.outsider).get(f"/api/v1/projects_gantt/projects/{g.p.pk}").status_code == 404
