"""F01 reference screens and F06 computed due dates."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError

from modules.legal.models import DeadlineRule, MatterType
from modules.legal.services import procedure as proc
from modules.legal.services import references as ref
from omni.core.permissions import PermissionDenied

from .conftest import api_as

MON = dt.date(2026, 12, 14)          # a Monday


def _rule(co, **kw) -> DeadlineRule:
    kw.setdefault("labels", {"fr": "Règle"})
    kw.setdefault("code", "r")
    return ref.save_rule(actor=co.head, entity_id=co.ent.id, **kw)


def test_calendar_days_extend_to_next_working_day(co):
    r = _rule(co, duration=5)                                  # Monday + 5 = Saturday → Monday
    assert ref.compute_due(co.ent.id, r, MON) == dt.date(2026, 12, 21)
    r = _rule(co, duration=5, extend_to_working_day=False)
    assert ref.compute_due(co.ent.id, r, MON) == dt.date(2026, 12, 19)


def test_working_days_and_months(co):
    r = _rule(co, duration=8, unit="working_days")             # skips the weekend
    assert ref.compute_due(co.ent.id, r, MON) == dt.date(2026, 12, 24)
    r = _rule(co, duration=1, unit="months")                   # 31 Jan + 1 month = 28 Feb (2026: Saturday) → 2 Mar
    assert ref.compute_due(co.ent.id, r, dt.date(2026, 1, 31)) == dt.date(2026, 3, 2)


def test_holidays_of_attendance_are_skipped(co, monkeypatch):
    monkeypatch.setattr(ref, "holidays", lambda entity_id, start, end: {dt.date(2026, 12, 25)})
    r = _rule(co, duration=11)                                 # Friday 25 December → Monday 28
    assert ref.compute_due(co.ent.id, r, MON) == dt.date(2026, 12, 28)


def test_deadline_from_rule(co):
    m = co.matter()
    rule = DeadlineRule.objects.get(entity=co.ent, code="appeal_1m")
    d = proc.add_deadline(actor=co.lawyer, matter=m, rule_id=rule.id, start_on=dt.date(2026, 12, 1))
    assert d.kind == "appeal" and d.title == rule.label() and d.due_on == dt.date(2027, 1, 1) and d.rule == rule
    with pytest.raises(ValidationError, match="runs from"):
        proc.add_deadline(actor=co.lawyer, matter=m, rule_id=rule.id)
    with pytest.raises(ValidationError, match="due date"):
        proc.add_deadline(actor=co.lawyer, matter=m, title="Sans date")
    own = proc.add_deadline(actor=co.lawyer, matter=m, rule_id=rule.id, start_on=dt.date(2026, 12, 1),
                            due_on=dt.date(2026, 12, 20))
    assert own.due_on == dt.date(2026, 12, 20)                 # an explicit due date wins


def test_reference_rules(co):
    with pytest.raises(PermissionDenied):
        ref.save_jurisdiction(actor=co.lawyer, entity_id=co.ent.id, code="x", labels={"fr": "X"})
    with pytest.raises(ValidationError):
        _rule(co, duration=0)
    with pytest.raises(ValidationError):
        ref.save_type(actor=co.head, entity_id=co.ent.id, code="litigation", labels={"fr": "Contentieux"},
                      prefix="LIT", kind="advice") if co.matter() else None   # used type: nature locked
    t = ref.save_type(actor=co.head, entity_id=co.ent.id, code="ip", labels={"fr": "Propriété intellectuelle"},
                      prefix="pi", kind="litigation", review_days=60)
    assert t.prefix == "PI" and MatterType.objects.get(pk=t.pk).review_days == 60
    j = ref.save_jurisdiction(actor=co.head, entity_id=co.ent.id, code="commercial", labels={"fr": "TC Douala"},
                              is_active=False)
    assert not j.is_active and j.label() == "TC Douala"


def test_reference_api(co):
    head = api_as(co.head)
    r = head.post("/api/v1/legal/references/rules", {"entity_id": co.ent.id, "code": "appeal_cm",
                                                     "labels": {"fr": "Appel (30 jours)"}, "duration": 30,
                                                     "kind": "appeal", "legal_basis": "Code de procédure"},
                  format="json")
    assert r.status_code == 201, r.content
    rid = r.json()["id"]
    due = head.get(f"/api/v1/legal/due-date?rule={rid}&start=2026-12-14").json()["due_on"]
    assert due == "2027-01-13"
    assert api_as(co.lawyer).post("/api/v1/legal/references/types", {"entity_id": co.ent.id, "code": "x",
                                                                      "labels": {"fr": "X"}, "prefix": "X"},
                                  format="json").status_code == 403
    m = co.matter()
    r = api_as(co.lawyer).post(f"/api/v1/legal/matters/{m.id}/deadlines", {"rule_id": rid,
                                                                          "start_on": "2026-12-14"}, format="json")
    assert r.json()["deadlines"][0]["due_on"] == "2027-01-13" and r.json()["deadlines"][0]["rule"]
    refs = api_as(co.lawyer).get(f"/api/v1/legal/references?entity={co.ent.id}").json()
    assert any(x["code"] == "appeal_cm" for x in refs["rules"])
    assert api_as(co.outsider).get(f"/api/v1/legal/due-date?rule={rid}&start=2026-12-14").status_code == 404


def test_errors_are_translated(co):
    from django.utils import translation
    with translation.override("fr"), pytest.raises(ValidationError, match="Indiquez un libellé"):
        ref.save_jurisdiction(actor=co.head, entity_id=co.ent.id, code="x", labels={})
