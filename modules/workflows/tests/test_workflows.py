"""Module 16 Workflows v0.2: one test per rule (RG01–RG18) and per acceptance criterion of docs/02."""
import datetime as dt

import pytest
from django.utils import timezone

from modules.workflows import services as s
from modules.workflows.models import (
    ChecklistItem,
    Delegation,
    Holiday,
    InstanceItem,
    Signature,
    StepTask,
    Trigger,
    TriggerRun,
    TriggerVersion,
    WorkCalendar,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowStep,
    WorkflowTransition,
)
from modules.workflows.workflows import definition_flow, instance_flow
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, assert_isolated, module_perms, world

M = "workflows"
pytestmark = pytest.mark.django_db
TODAY = timezone.localdate()


@pytest.fixture
def w():
    w = world("workflows", "tasks")
    perms = module_perms(M)
    w.boss = holder(PositionFactory(unit=w.unit, title="Directeur"), *perms)
    w.clerk = holder(PositionFactory(unit=w.unit, title="Agent"), *perms)
    return w


def setp(w, key, value):
    set_setting(M, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def circuit(w, code="purchase", steps=(("check", "boss"),), form=None, publish=True, **kw):
    d = WorkflowDefinition.objects.create(entity=w.a, code=code, name=code.title(), form_schema=form or [], **kw)
    for n, (key, who) in enumerate(steps, 1):
        extra = who if isinstance(who, dict) else {"assignment": "user", "assignee_user": getattr(w, who)}
        WorkflowStep.objects.create(entity=w.a, definition=d, key=key, name=key.title(), order=n, **extra)
    if publish:
        definition_flow.run(d, "publish", actor=w.manager)
        d.refresh_from_db()
    return d


def request(w, d, by=None, data=None, subject="Achat de chaises"):
    i = WorkflowInstance(entity=w.a, definition=d, subject=subject, data=data or {})
    s.validate_instance(i)
    from omni.vertical import assign_number
    assign_number(i, module=M, setting="numbering.pattern", name="instance")
    i.save()
    return instance_flow.run(i, "submit", actor=by or w.clerk)


def task_of(i) -> StepTask:
    i.refresh_from_db()
    return i.current_step


# ── Contract, defaults, isolation ─────────────────────────────────────────────────────────────
def test_contract_defaults_isolation(w):
    assert_contract(M)
    assert_defaults_idempotent(M, w.a)
    assert WorkCalendar.objects.filter(entity=w.a, is_default=True).exists()
    d = circuit(w)
    assert_isolated(w.api_b, "workflows/definitions", d.pk)


# ── SD02 Circuits ──────────────────────────────────────────────────────────────────────────────
def test_rg01_publish_needs_contiguous_steps(w):
    d = WorkflowDefinition.objects.create(entity=w.a, code="empty", name="Vide")
    with pytest.raises(BusinessRuleError, match="RG01"):
        definition_flow.run(d, "publish", actor=w.manager)
    WorkflowStep.objects.create(entity=w.a, definition=d, key="a", name="A", order=2, assignee_user=w.boss)
    with pytest.raises(BusinessRuleError, match="RG01"):
        definition_flow.run(d, "publish", actor=w.manager)


def test_rg02_published_is_frozen_and_new_version_retires_the_old(w):
    d = circuit(w, steps=(("check", "boss"), ("pay", "manager")))
    with pytest.raises(BusinessRuleError, match="RG02"):
        s.validate_definition(d)
    v2 = s.new_version(d, w.manager)
    assert v2.version == 2 and v2.status == "draft" and v2.steps.count() == 2
    with pytest.raises(BusinessRuleError, match="RG02"):
        s.new_version(d, w.manager)
    definition_flow.run(v2, "publish", actor=w.manager)
    d.refresh_from_db()
    assert d.status == "retired"


def test_rg03_form_schema_validated(w):
    with pytest.raises(BusinessRuleError, match="RG03"):
        s.validate_form_schema([{"name": "a", "type": "color"}])
    with pytest.raises(BusinessRuleError, match="RG03"):
        s.validate_form_schema([{"name": "a"}, {"name": "a"}])
    with pytest.raises(BusinessRuleError, match="RG03"):
        s.validate_form_schema([{"name": "c", "type": "choice"}])


# ── SD03 Requests ──────────────────────────────────────────────────────────────────────────────
def test_rg04_data_must_match_the_form(w):
    d = circuit(w, form=[{"name": "amount", "type": "decimal", "required": True},
                         {"name": "kind", "type": "choice", "options": ["a", "b"]}])
    with pytest.raises(BusinessRuleError, match="RG04"):
        request(w, d, data={})
    with pytest.raises(BusinessRuleError, match="RG04"):
        request(w, d, data={"amount": "abc"})
    with pytest.raises(BusinessRuleError, match="RG04"):
        request(w, d, data={"amount": "10", "kind": "z"})
    i = request(w, d, data={"amount": "10", "kind": "a"})
    assert i.status == "in_progress" and i.number.startswith("WF-")


def test_f05_sequential_approval_to_the_end(w):
    d = circuit(w, steps=(("check", "boss"), ("pay", "manager")))
    i = request(w, d)
    t1 = task_of(i)
    assert t1.assignee_user == w.boss and t1.due_on is not None
    s.approve(t1, w.boss, {})
    t2 = task_of(i)
    assert t2.step.key == "pay"
    s.approve(t2, w.manager, {})
    i.refresh_from_db()
    assert i.status == "approved" and i.decided_at and i.current_step is None
    assert list(i.journal.values_list("action", flat=True))[:2] == ["submitted", "step_opened"]


def test_rg05_requester_never_decides_own_request(w):
    d = circuit(w, steps=(("check", "clerk"),))
    i = request(w, d, by=w.clerk)
    with pytest.raises(BusinessRuleError, match="RG05"):
        s.approve(task_of(i), w.clerk, {})
    setp(w, "allow_self_approval", True)
    s.approve(task_of(i), w.clerk, {})


def test_rg06_only_the_assignee_or_a_unit_member_decides(w):
    other = holder(PositionFactory(unit=PositionFactory().unit, title="Ailleurs"), *module_perms(M))
    d = circuit(w, steps=(("check", {"assignment": "unit", "assignee_unit": w.unit}),))
    i = request(w, d, by=w.manager)
    with pytest.raises((BusinessRuleError, PermissionDenied)):
        s.approve(task_of(i), other, {})
    s.approve(task_of(i), w.boss, {})          # member of the unit
    i.refresh_from_db()
    assert i.status == "approved"


def test_rg07_due_dates_skip_weekends_and_holidays(w):
    cal = WorkCalendar.objects.get(entity=w.a)
    friday = TODAY + dt.timedelta(days=(4 - TODAY.weekday()) % 7)
    Holiday.objects.create(entity=w.a, calendar=cal, date=friday + dt.timedelta(days=3), label="Férié")
    assert s.add_working_days(w.a.pk, friday, 1) == friday + dt.timedelta(days=4)   # Monday off → Tuesday


def test_rg08_conditional_transition_and_default(w):
    d = circuit(w, steps=(("check", "boss"), ("director", "manager"), ("pay", "clerk")), publish=False,
                form=[{"name": "amount", "type": "decimal"}])
    check, director, pay = d.steps.order_by("order")
    WorkflowTransition.objects.create(entity=w.a, definition=d, source=check, target=director, name="Gros montant",
                                      condition=[{"field": "amount", "op": "gte", "value": 1000000}])
    WorkflowTransition.objects.create(entity=w.a, definition=d, source=check, target=pay, is_default=True)
    definition_flow.run(d, "publish", actor=w.manager)
    d.refresh_from_db()
    big = request(w, d, by=w.manager, data={"amount": "2000000"}, subject="Gros")
    small = request(w, d, by=w.manager, data={"amount": "5000"}, subject="Petit")
    s.approve(task_of(big), w.boss, {})
    s.approve(task_of(small), w.boss, {})
    assert task_of(big).step.key == "director" and task_of(small).step.key == "pay"
    with pytest.raises(BusinessRuleError, match="RG08"):
        s.validate_conditions([{"field": "x", "op": "like"}])


def test_rg09_required_checklist_before_approval(w):
    d = circuit(w, steps=(("check", {"assignment": "user", "assignee_user": w.boss,
                                     "checklist": [{"label": "Devis joint", "required": True}]}),))
    i = request(w, d)
    t = task_of(i)
    with pytest.raises(BusinessRuleError, match="RG09"):
        s.approve(t, w.boss, {})
    s.tick(ChecklistItem.objects.get(task=t), w.boss)
    s.approve(t, w.boss, {})


def test_rg10_signature_step_and_digest(w):
    d = circuit(w, steps=(("sign", {"assignment": "user", "assignee_user": w.boss, "kind": "signature"}),))
    i = request(w, d)
    InstanceItem.objects.create(entity=w.a, instance=i, kind="note", name="Engagement", note="Je m'engage")
    t = task_of(i)
    with pytest.raises(BusinessRuleError, match="RG10"):
        s.approve(t, w.boss, {})
    sig = Signature.objects.get(task=t)
    with pytest.raises(BusinessRuleError, match="RG10"):
        s.sign(sig, w.clerk)
    s.sign(sig, w.boss, {"comment": "Lu et approuvé"})
    sig.refresh_from_db()
    assert sig.status == "signed" and len(sig.digest) == 64
    s.approve(t, w.boss, {})


def test_rg11_rejection_needs_a_reason_and_ends_the_request(w):
    d = circuit(w)
    i = request(w, d)
    with pytest.raises(BusinessRuleError, match="RG11"):
        s.reject(task_of(i), w.boss, {})
    s.reject(task_of(i), w.boss, {"comment": "Budget épuisé"})
    i.refresh_from_db()
    assert i.status == "rejected"


def test_rg12_cancel_by_requester_closes_waiting_steps(w):
    d = circuit(w)
    i = request(w, d)
    t = task_of(i)
    instance_flow.run(i, "cancel", actor=w.clerk, data={"reason": "Plus utile"})
    t.refresh_from_db()
    assert t.status == "cancelled"


def test_rg13_delegation_routes_tasks_and_refuses_chains(w):
    Delegation.objects.create(entity=w.a, delegator=w.boss, delegate=w.manager, starts_on=TODAY,
                              ends_on=TODAY + dt.timedelta(days=5))
    i = request(w, circuit(w))
    t = task_of(i)
    assert t.assignee_user == w.manager and t.acting_for == w.boss
    chain = Delegation(entity=w.a, delegator=w.manager, delegate=w.boss, starts_on=TODAY, ends_on=TODAY)
    with pytest.raises(BusinessRuleError, match="RG13"):
        s.validate_delegation(chain)
    with pytest.raises(BusinessRuleError, match="RG13"):
        s.validate_delegation(Delegation(entity=w.a, delegator=w.clerk, delegate=w.clerk, starts_on=TODAY,
                                         ends_on=TODAY))
    with pytest.raises(BusinessRuleError, match="RG13"):
        s.validate_delegation(Delegation(entity=w.a, delegator=w.clerk, delegate=w.boss, starts_on=TODAY,
                                         ends_on=TODAY + dt.timedelta(days=400)))


def test_rg14_external_link_single_use(w):
    d = circuit(w, steps=(("notary", {"assignment": "external", "external_email": "notaire@example.org"}),))
    i = request(w, d)
    t = task_of(i)
    token = s.issue_link(t, w.manager)["token"]
    r = w.api.get(f"/api/v1/workflows/decision/{token}")
    assert r.status_code == 200 and r.json()["step"] == "Notary"
    assert w.api.post(f"/api/v1/workflows/decision/{token}", {"decision": "approved"}, format="json").json()["ok"]
    i.refresh_from_db()
    assert i.status == "approved"
    with pytest.raises(BusinessRuleError, match="RG14"):
        s.external_decide(token, "approved")


def test_rg15_reminders_and_escalation(w):
    d = circuit(w, steps=(("check", {"assignment": "user", "assignee_user": w.boss, "due_days": 1}),))
    i = request(w, d)
    later = TODAY + dt.timedelta(days=15)
    r = s.daily(w.a.pk, today=later)
    assert r == {"reminded": 1, "escalated": 1}
    assert s.daily(w.a.pk, today=later) == {"reminded": 0, "escalated": 0}
    assert task_of(i).escalated_at is not None


def test_rg18_pieces_are_versioned(w):
    i = request(w, circuit(w))
    a = InstanceItem(entity=w.a, instance=i, kind="note", name="Devis", note="v1")
    s.validate_item(a)
    a.save()
    b = InstanceItem(entity=w.a, instance=i, kind="note", name="Devis", note="v2")
    s.validate_item(b)
    b.save()
    a.refresh_from_db()
    assert b.version == 2 and b.previous == a and not a.is_current


# ── SD05 Triggers ──────────────────────────────────────────────────────────────────────────────
def test_rg16_trigger_starts_a_circuit_on_matching_event(w):
    d = circuit(w, form=[{"name": "amount", "type": "decimal"}])
    t = Trigger.objects.create(entity=w.a, name="Gros achats", event="workflows.instance.approved",
                               conditions=[{"field": "status", "op": "eq", "value": "approved"}], definition=d,
                               config={"subject": "Contrôle de {number}"})
    run = s.run_trigger(t, "workflows.instance.approved", {"id": 9, "entity_id": w.a.pk, "status": "approved",
                                                           "number": "WF-1"})
    assert run.status == "done", run.output
    assert WorkflowInstance.objects.filter(entity=w.a, subject="Contrôle de WF-1", status="in_progress").exists()
    skip = s.run_trigger(t, "workflows.instance.approved", {"id": 9, "entity_id": w.a.pk, "status": "draft"})
    assert skip.status == "skipped"
    assert s.test_trigger(t, w.manager, {"payload": {"status": "approved"}})["would_run"]


def test_rg17_trigger_versions_and_loop_guard(w):
    d = circuit(w)
    t = Trigger.objects.create(entity=w.a, name="Boucle", event="workflows.instance.submitted", definition=d)
    t.conditions = [{"field": "priority", "op": "eq", "value": "urgent"}]
    s.validate_trigger(t)
    t.save()
    assert TriggerVersion.objects.filter(trigger=t).count() == 2 and t.version == 2
    with pytest.raises(BusinessRuleError, match="RG17"):
        s.validate_trigger(Trigger(entity=w.a, name="x", event="workflows.trigger.run", action="log"))
    t.conditions = []
    t.save()
    s._depth.n = 3                    # already at the P07 limit: nothing runs
    try:
        s.on_event("workflows.instance.submitted", {"id": 1, "entity_id": w.a.pk})
    finally:
        s._depth.n = 0
    assert not TriggerRun.objects.filter(trigger=t).exists()


# ── API ────────────────────────────────────────────────────────────────────────────────────────
def test_api_my_tasks_and_decision(w):
    from omni.vertical_testing import client
    i = request(w, circuit(w))
    boss = client(w.boss)
    rows = boss.get("/api/v1/workflows/my-tasks").json()["data"]
    assert [r["instance_id"] for r in rows] == [i.pk]
    r = boss.post(f"/api/v1/workflows/tasks/{rows[0]['id']}/approve", {"comment": "OK"}, format="json")
    assert r.status_code == 200, r.content
    i.refresh_from_db()
    assert i.status == "approved"


def test_every_emitted_event_is_declared():
    import pathlib
    import re

    from omni.events import bus
    src = (pathlib.Path(__file__).parents[1] / "services.py").read_text(encoding="utf-8")
    names = {f"workflows.{n}" for n in re.findall(r'emit\(P \+ "([a-z_.]+)"', src)}
    assert names and names <= set(bus.catalog), names - set(bus.catalog)
