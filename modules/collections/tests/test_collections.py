"""Module 126: receivables and aged balance (RG01, R01, R02), run (RG02, RG03, RG06), disputes (RG04),
promises and plans (RG05), litigation (RG07), penalties in the text (RG08), rights and API."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.collections import interop
from modules.collections import services as svc
from modules.collections.models import Case, Promise, Reminder, Scenario
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.events import bus

D = dt.date
TODAY = D(2026, 6, 30)


def books(c):
    c.invoice("C1", "Boulangerie Akwa", "300000", D(2026, 3, 1), D(2026, 3, 31))      # 91 days late
    c.invoice("C1", "Boulangerie Akwa", "200000", D(2026, 5, 1), D(2026, 5, 31))      # 30 days late
    c.invoice("C1", "Boulangerie Akwa", "100000", D(2026, 6, 20), D(2026, 7, 20))     # not due
    c.paid("C1", "Boulangerie Akwa", "250000", D(2026, 6, 1))                          # settles the oldest first
    c.invoice("C2", "Pharmacie du Port", "500", D(2026, 4, 1), D(2026, 4, 30))        # below P04


def test_rg01_fifo_and_aged_balance(c):
    books(c)
    acc = interop.receivables(c.entity.id)["C1"]
    assert acc.balance == Decimal("350000") and acc.overdue(TODAY) == Decimal("250000")
    r = svc.aged_balance(c.entity.id, TODAY)
    row = next(x for x in r["rows"] if x["partner_ref"] == "C1")
    assert (row["d90_plus"], row["d1_30"], row["not_due"]) == (Decimal("50000"), Decimal("200000"), Decimal("100000"))
    assert r["dso"] is not None


def test_rg02_rg03_case_and_one_reminder_a_day(c):
    books(c)
    s1 = svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    assert s1["opened"] == 1 and s1["reminders"] == 1                      # C2 is below the 1 000 floor
    case = Case.objects.get(entity=c.entity, partner_ref="C1")
    assert case.overdue == Decimal("250000") and case.level == 1
    assert svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)["reminders"] == 0
    for n in range(1, 4):
        svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY + dt.timedelta(days=n))
    case.refresh_from_db()
    assert case.level == 4 and case.suggest_legal                           # 91 days: every step passed
    r = case.reminders.get(level=3)
    assert r.channel == "letter" and "Boulangerie Akwa" in r.body and "250 000 XAF" in r.body


def test_rg04_dispute_suspends_then_resumes(c):
    books(c)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    case = Case.objects.get(partner_ref="C1", entity=c.entity)
    with pytest.raises(ValidationError):
        svc.open_dispute(actor=c.collector, case=case, amount="50000", reason=" ")
    d = svc.open_dispute(actor=c.collector, case=case, amount="50000", reason="Livraison incomplète")
    assert not case.reminders.filter(state=Reminder.State.TO_SEND).exists()
    assert svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY + dt.timedelta(days=2))["reminders"] == 0
    svc.resolve_dispute(actor=c.collector, dispute=d, resolution="Avoir de 50 000 émis")
    case.refresh_from_db()
    assert case.status == Case.Status.ACTIVE


def test_rg05_promise_kept_and_broken(c, django_capture_on_commit_callbacks):
    books(c)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    case = Case.objects.get(partner_ref="C1", entity=c.entity)
    day1 = timezone.localdate() + dt.timedelta(days=1)                        # promises must lie ahead
    day2 = day1 + dt.timedelta(days=1)
    with pytest.raises(ValidationError):
        svc.promise(actor=c.collector, case=case, amount="300000", due_on=day1 + dt.timedelta(days=7))
    p1 = svc.promise(actor=c.collector, case=case, amount="100000", due_on=day1)
    p2 = svc.promise(actor=c.collector, case=case, amount="150000", due_on=day2)
    c.paid("C1", "Boulangerie Akwa", "100000", day1)
    seen = []
    bus.subscribe("collections.promise_broken", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        svc.run(actor=c.boss, entity_id=c.entity.id, on=day2 + dt.timedelta(days=5))  # both due + 3 days of grace
    p1.refresh_from_db(), p2.refresh_from_db(), case.refresh_from_db()
    assert (p1.state, p2.state) == (Promise.State.KEPT, Promise.State.BROKEN)
    assert case.status == Case.Status.ACTIVE and Decimal(seen[0]["amount"]) == 150000


def test_f06_payment_plan_splits_the_overdue(c):
    books(c)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    case = Case.objects.get(partner_ref="C1", entity=c.entity)
    plan = svc.payment_plan(actor=c.collector, case=case, installments=3, first_due=D(2027, 1, 15))
    assert [p.due_on for p in plan] == [D(2027, 1, 15), D(2027, 2, 15), D(2027, 3, 15)]
    assert sum(p.amount for p in plan) == Decimal("250000") and len({p.plan_ref for p in plan}) == 1


def test_rg06_paid_case_closes(c, django_capture_on_commit_callbacks):
    books(c)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    c.paid("C1", "Boulangerie Akwa", "250000", TODAY)
    seen = []
    bus.subscribe("collections.case_closed", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        assert svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)["closed"] == 1
    assert Case.objects.get(partner_ref="C1", entity=c.entity).status == Case.Status.CLOSED and seen


def test_rg07_litigation_needs_reason_and_right(c, django_capture_on_commit_callbacks):
    books(c)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    case = Case.objects.get(partner_ref="C1", entity=c.entity)
    with pytest.raises(PermissionDenied):
        svc.escalate(actor=c.collector, case=case, reason="x")
    with pytest.raises(ValidationError):
        svc.escalate(actor=c.boss, case=case, reason="")
    seen = []
    bus.subscribe("collections.case_escalated", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        svc.escalate(actor=c.boss, case=case, reason="Trois relances sans réponse")
    assert seen[0]["overdue"] == "250000.0000"
    with pytest.raises(InvalidTransition):
        svc.promise(actor=c.collector, case=case, amount="1000", due_on=D(2026, 12, 31))


def test_rg08_interest_and_indemnity_in_text(c):
    set_setting("collections", "penalty.interest_rate", "10", actor=c.boss, target_id=c.entity.id)
    set_setting("collections", "penalty.fixed_indemnity", "15000", actor=c.boss, target_id=c.entity.id)
    books(c)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    case = Case.objects.get(partner_ref="C1", entity=c.entity)
    step = case.scenario.steps.get(level=3)
    _subject, body = svc.render(step, case, TODAY)
    assert "6 233 XAF" in body and "15 000 XAF" in body          # 250 000 × 10 % × 91 / 365


def test_scenario_steps_are_ordered(c):
    sc = Scenario.objects.get(entity=c.entity, is_default=True)
    with pytest.raises(ValidationError):
        svc.save_step(actor=c.boss, scenario=sc, level=5, days_after_due=10, channel="sms", subject="x", body="y")
    s = svc.save_step(actor=c.boss, scenario=sc, level=5, days_after_due=60, channel="sms", subject="SMS",
                      body="Dernier rappel {overdue}")
    assert s.level == 5


def test_rights_isolation_and_api(c):
    from rest_framework.test import APIClient

    books(c)
    with pytest.raises(PermissionDenied):
        svc.run(actor=c.collector, entity_id=c.entity.id, on=TODAY)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    api = APIClient()
    api.force_authenticate(c.collector)
    data = api.get(f"/api/v1/collections/receivables?entity={c.entity.id}").json()
    assert data["to_send"] == 1 and any(r["case_status"] == "active" for r in data["rows"])
    case = Case.objects.get(partner_ref="C1", entity=c.entity)
    detail = api.get(f"/api/v1/collections/cases/{case.pk}").json()
    assert len(detail["items"]) == 3 and detail["reminders"][0]["level"] == 1
    rid = detail["reminders"][0]["id"]
    assert api.post(f"/api/v1/collections/reminders/{rid}/send", {}, format="json").status_code == 422
    assert api.post(f"/api/v1/collections/cases/{case.pk}/email", {"email": "compta@akwa.cm"},
                    format="json").json()["email"] == "compta@akwa.cm"
    assert api.post(f"/api/v1/collections/reminders/{rid}/send", {}, format="json").json()["state"] == "sent"
    out = APIClient()
    out.force_authenticate(c.outsider)
    assert out.get(f"/api/v1/collections/cases/{case.pk}").status_code == 403


def test_f05_email_reminder_goes_to_contact_address(c, mailoutbox):
    from modules.contacts.models import Contact

    books(c)
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    r = Reminder.objects.get(case__partner_ref="C1", level=1)
    assert r.channel == "email"
    with pytest.raises(ValidationError):                                    # no address anywhere
        svc.send_reminder(actor=c.collector, reminder=r)
    r.refresh_from_db()
    assert r.state == Reminder.State.TO_SEND and not mailoutbox
    Contact.objects.create(entity=c.entity, kind="company", name="Boulangerie AKWA", email="compta@akwa.cm")
    svc.send_reminder(actor=c.collector, reminder=r)
    r.refresh_from_db()
    assert r.state == Reminder.State.SENT and r.sent_to == "compta@akwa.cm"
    assert mailoutbox[0].to == ["compta@akwa.cm"] and "250 000 XAF" in mailoutbox[0].body
    case = r.case
    svc.set_email(actor=c.collector, case=case, email="recouvrement@akwa.cm")   # the case address wins
    assert svc.recipient(case) == "recouvrement@akwa.cm"
    with pytest.raises(ValidationError):
        svc.set_email(actor=c.collector, case=case, email="pas-une-adresse")


def test_p06_nightly_run_emails_reminders(c, mailoutbox):
    books(c)
    set_setting("collections", "reminders.auto_email", True, actor=c.boss, target_id=c.entity.id)
    stats = svc.run(actor=None, entity_id=c.entity.id, on=TODAY)            # no address: stays to send
    assert stats["emailed"] == 0 and Reminder.objects.get(case__partner_ref="C1").state == "to_send"
    Case.objects.filter(partner_ref="C1").update(email="compta@akwa.cm")
    Reminder.objects.all().delete()
    Case.objects.filter(partner_ref="C1").update(level=0)
    stats = svc.run(actor=None, entity_id=c.entity.id, on=TODAY)
    assert stats["emailed"] == 1 and len(mailoutbox) == 1
