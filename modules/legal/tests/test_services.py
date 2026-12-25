from __future__ import annotations

import datetime as dt
from decimal import Decimal
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.legal import defaults
from modules.legal.models import Deadline, Hearing, Matter, MatterType
from modules.legal.selectors import allowed_actions, report_exposure, report_outcomes, sees_inside, visible_matters
from modules.legal.services import matters as svc
from modules.legal.services import procedure as proc
from modules.legal.settings import advice_type_ok, has_manager, has_type, pattern_valid
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

S = Matter.Status
TODAY = timezone.localdate


def _at(days: int, hour: int = 9) -> dt.datetime:
    return timezone.make_aware(dt.datetime.combine(TODAY() + dt.timedelta(days=days), dt.time(hour)))


def test_defaults_and_checks(co):
    assert defaults.install(co.ent) == {"types": 0, "jurisdictions": 0, "rules": 0, "pack_rules": 0}
    assert has_type(co.ent.id) and pattern_valid(co.ent.id) and advice_type_ok(co.ent.id) and has_manager(co.ent.id)
    MatterType.objects.filter(entity=co.ent, code="advice").update(is_active=False)
    assert not advice_type_ok(co.ent.id)


def test_f02_rg01_open_with_type_prefix(co):
    m = co.matter(claimed_amount="12500000", our_role="defendant", jurisdiction_id=co.court.id)
    assert m.number == f"LIT-{TODAY().year}-0001" and m.kind == "litigation" and m.status == S.OPEN
    assert m.owner == co.lawyer and m.currency and m.next_review_on == TODAY() + dt.timedelta(days=90)
    assert m.notes.count() == 1
    with pytest.raises(PermissionDenied):
        co.matter(actor=co.employee)
    with pytest.raises(ValidationError):
        co.matter(claimed_amount="-5")


def test_rg04_probable_risk_needs_provision(co, django_capture_on_commit_callbacks):
    with pytest.raises(ValidationError, match="provision"):
        co.matter(risk="probable")
    m = co.matter(risk="possible", claimed_amount="1000000")
    with mock.patch("modules.legal.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        m = svc.update_matter(actor=co.lawyer, matter=m, changes={"risk": "probable", "provision_amount": "600000"})
    event, payload = pub.call_args.args
    assert event == "legal.provision_changed" and payload["provision"] == "600000.00" and payload["previous"] == "0.00"
    assert "risk: possible → probable" in m.notes.first().text
    set_setting("legal", "risk.provision_required", False, actor=co.head, target_id=co.ent.id)
    assert co.matter(risk="probable").risk == "probable"


def test_f03_advice_request_cycle(co, django_capture_on_commit_callbacks):
    with mock.patch("modules.legal.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        m = svc.request_advice(actor=co.employee, entity_id=co.ent.id, title="Clause de non-concurrence",
                               question="Peut-on l'imposer à un distributeur ?", unit_id=co.sales.id)
    assert m.status == S.REQUESTED and m.number.startswith("CON-") and m.kind == "advice"
    assert co.head.pk in pub.call_args.args[1]["recipient_ids"]
    assert allowed_actions(co.employee, m) == []
    assert "assign" in allowed_actions(co.sales_lawyer, m)               # can take it for themself
    with pytest.raises(PermissionDenied):
        svc.assign_matter(actor=co.sales_lawyer, matter=m, owner_id=co.lawyer.pk)
    m = svc.assign_matter(actor=co.head, matter=m, owner_id=co.sales_lawyer.pk)
    assert m.status == S.OPEN and m.owner == co.sales_lawyer
    with pytest.raises(ValidationError, match="advice"):
        svc.close_matter(actor=co.sales_lawyer, matter=m, outcome="advice_given")
    with mock.patch("modules.legal.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        m = svc.close_matter(actor=co.sales_lawyer, matter=m, outcome="advice_given",
                             advice="Oui, limitée à 1 an et au territoire concédé.")
    assert m.status == S.CLOSED and pub.call_args.args[1]["recipient_ids"] == [co.employee.pk]
    assert not sees_inside(co.employee, m) and m in visible_matters(co.employee)


def test_assign_requires_a_handler(co):
    m = svc.request_advice(actor=co.employee, entity_id=co.ent.id, title="Q", question="?")
    with pytest.raises(ValidationError, match="does not handle"):
        svc.assign_matter(actor=co.head, matter=m, owner_id=co.finance.pk)


def test_rg02_rg03_visibility_and_confidentiality(co):
    public = co.matter()
    secret = co.matter(confidential=True, title="Enquête interne")
    sales_m = co.matter(actor=co.sales_lawyer, unit_id=co.sales.id)
    assert set(visible_matters(co.lawyer)) == {public, secret, sales_m}       # owner of the secret one
    assert set(visible_matters(co.finance)) == {public, sales_m}              # view, not confidential
    assert set(visible_matters(co.sales_lawyer)) == {sales_m}                 # unit scope
    assert set(visible_matters(co.head)) == {public, secret, sales_m}         # admin
    assert not visible_matters(co.employee).exists() and not visible_matters(co.outsider).exists()
    svc.set_members(actor=co.lawyer, matter=secret, user_ids=[co.finance.pk])
    assert secret in visible_matters(co.finance)
    with pytest.raises(PermissionDenied):
        svc.update_matter(actor=co.finance, matter=public, changes={"title": "x"})


def test_f05_hearings_and_postponement(co):
    m = co.matter(jurisdiction_id=co.court.id)
    h = proc.add_hearing(actor=co.lawyer, matter=m, starts_at=_at(10))
    assert h.jurisdiction == co.court
    with pytest.raises(ValidationError):
        proc.postpone_hearing(actor=co.lawyer, hearing=h, new_start=_at(5))
    with pytest.raises(ValidationError, match="not taken place"):
        proc.hold_hearing(actor=co.lawyer, hearing=h, report="x")
    nxt = proc.postpone_hearing(actor=co.lawyer, hearing=h, new_start=_at(40), reason="Renvoi à la demande adverse")
    h.refresh_from_db()
    assert h.status == "postponed" and h.postponed_to == nxt and nxt.status == "scheduled"
    with pytest.raises(InvalidTransition):
        proc.cancel_hearing(actor=co.lawyer, hearing=h, reason="x")
    Hearing.objects.filter(pk=nxt.pk).update(starts_at=_at(-1))
    held = proc.hold_hearing(actor=co.lawyer, hearing=nxt, report="Plaidoiries ; délibéré au 15")
    assert held.status == "held"


def test_rg06_closing_and_provision_reversal(co, django_capture_on_commit_callbacks):
    m = co.matter(risk="probable", provision_amount="500000", claimed_amount="900000")
    proc.add_hearing(actor=co.lawyer, matter=m, starts_at=_at(3))
    d = proc.add_deadline(actor=co.lawyer, matter=m, title="Délai d'appel", due_on=TODAY() + dt.timedelta(days=30),
                          kind="appeal")
    with pytest.raises(ValidationError, match="hearing"):
        svc.close_matter(actor=co.lawyer, matter=m, outcome="won")
    proc.cancel_hearing(actor=co.lawyer, hearing=m.hearings.get(), reason="Désistement adverse")
    with pytest.raises(ValidationError, match="Deadlines"):
        svc.close_matter(actor=co.lawyer, matter=m, outcome="won")
    set_setting("legal", "closing.drop_open_deadlines", True, actor=co.head, target_id=co.ent.id)
    with pytest.raises(ValidationError, match="outcome"):
        svc.close_matter(actor=co.lawyer, matter=m, outcome="maybe")
    with mock.patch("modules.legal.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        m = svc.close_matter(actor=co.lawyer, matter=m, outcome="withdrawn", summary="Désistement")
    assert m.provision_amount == 0 and m.status == S.CLOSED
    d.refresh_from_db()
    assert d.status == "dropped"
    assert [c.args[0] for c in pub.call_args_list] == ["legal.provision_changed", "legal.matter_closed"]
    with pytest.raises(InvalidTransition):
        svc.update_matter(actor=co.lawyer, matter=m, changes={"title": "x"})       # RG08
    with pytest.raises(PermissionDenied):
        svc.reopen_matter(actor=co.lawyer, matter=m, reason="Appel adverse")
    assert svc.reopen_matter(actor=co.head, matter=m, reason="Appel adverse").status == S.OPEN


def test_suspend_resume_cancel(co):
    m = co.matter()
    proc.add_deadline(actor=co.lawyer, matter=m, title="Conclusions", due_on=TODAY() + dt.timedelta(days=5))
    m = svc.suspend_matter(actor=co.lawyer, matter=m, reason="Médiation en cours")
    assert "resume" in allowed_actions(co.lawyer, m)
    m = svc.resume_matter(actor=co.lawyer, matter=m)
    with pytest.raises(PermissionDenied):
        svc.cancel_matter(actor=co.lawyer, matter=m, reason="Doublon")
    m = svc.cancel_matter(actor=co.head, matter=m, reason="Doublon")
    assert m.status == S.CANCELLED and not m.deadlines.filter(status="open").exists()


def test_parties_costs_and_reports(co):
    m = co.matter(risk="possible", claimed_amount="2000000")
    p = co.matter(risk="probable", provision_amount="300000", claimed_amount="400000")
    svc.add_party(actor=co.lawyer, matter=m, contact_id=co.opponent.id, role="opponent")
    with pytest.raises(ValidationError):
        svc.add_party(actor=co.lawyer, matter=m, contact_id=co.opponent.id, role="opponent")
    proc.add_cost(actor=co.lawyer, matter=m, kind="fees", amount="250000", spent_on=TODAY(),
                  supplier_id=co.counsel.id)
    with pytest.raises(ValidationError):
        proc.add_cost(actor=co.lawyer, matter=m, kind="fees", amount="0", spent_on=TODAY())
    r = report_exposure(co.ent.id)
    assert r["claimed"] == Decimal("2400000") and r["provision"] == Decimal("300000")
    assert r["contingent"] == Decimal("2000000")
    svc.close_matter(actor=co.lawyer, matter=p, outcome="won")
    assert report_outcomes(co.ent.id, TODAY(), TODAY())["success_rate"] == 100.0


def test_f12_daily_reminders(co, django_capture_on_commit_callbacks):
    m = co.matter()
    proc.add_deadline(actor=co.lawyer, matter=m, title="Appel", due_on=TODAY() + dt.timedelta(days=7))
    late = proc.add_deadline(actor=co.lawyer, matter=m, title="Conclusions", due_on=TODAY() + dt.timedelta(days=2))
    Deadline.objects.filter(pk=late.pk).update(due_on=TODAY() - dt.timedelta(days=1))
    proc.add_deadline(actor=co.lawyer, matter=m, title="Sans rappel", due_on=TODAY() + dt.timedelta(days=3))
    proc.add_hearing(actor=co.lawyer, matter=m, starts_at=_at(1))
    Matter.objects.filter(pk=m.pk).update(next_review_on=TODAY())
    with mock.patch("modules.legal.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        out = proc.daily()
        again = proc.daily()
    assert out == {"deadline_reminders": 1, "overdue": 1, "hearings": 1, "reviews": 1}
    assert again == {"deadline_reminders": 0, "overdue": 0, "hearings": 0, "reviews": 0}
    overdue = next(c.args[1] for c in pub.call_args_list if c.args[0] == "legal.deadline_overdue")
    assert co.head.pk in overdue["recipient_ids"] and "Conclusions" in overdue["title"]
    m = svc.update_matter(actor=co.lawyer, matter=m, changes={"risk": "remote"})
    assert m.next_review_on > TODAY()
