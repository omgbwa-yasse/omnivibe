"""Acceptance criteria of docs/02-fonctionnalites.md, named after F and RG codes."""
from __future__ import annotations

import datetime as dt
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.quality import defaults, selectors
from modules.quality.models import Action, NcCategory, NonConformity
from modules.quality.services import actions as acts
from modules.quality.services import nonconformities as ncs
from modules.quality.services import processes, reviews
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

S = NonConformity.Status


def analysed(co, nc, actor=None):
    return ncs.update_analysis(actor=actor or co.manager, nc=nc, changes={"root_cause": "Réglage de la capsuleuse"})


def action(co, nc, owner=None, **kw):
    kw.setdefault("title", "Recalibrer la capsuleuse")
    return acts.create_action(actor=co.manager, entity_id=co.ent.id, nonconformity=nc,
                              owner_id=(owner or co.bob).pk, **kw)


# F03 — declare
def test_f03_number_owner_and_notification(co, django_capture_on_commit_callbacks):
    with mock.patch("modules.quality.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        nc = co.nc(process_id=co.purchasing.id, category_id=co.product.id)
    year = timezone.localdate().year
    assert nc.number == f"NC-{year}-0001" and nc.status == S.DECLARED
    assert nc.owner == co.buyer and nc.severity == "major"            # RG07, category default
    assert pub.call_args.args[0] == "quality.nc_declared"
    assert pub.call_args.args[1]["recipient_ids"] == [co.buyer.pk]
    assert co.nc().number == f"NC-{year}-0002"                         # RG01


def test_f03_owner_defaults_to_reporter_without_process_owner(co):
    assert co.nc(process_id=co.production.id).owner == co.alice


def test_f03_complaint_needs_the_customer(co):
    with pytest.raises(ValidationError):
        co.nc(source="customer")
    assert co.nc(source="customer", customer="Hôtel du Port").customer == "Hôtel du Port"


def test_f03_needs_declare_right_and_valid_refs(co):
    with pytest.raises(PermissionDenied):
        ncs.create_nonconformity(actor=co.outsider, entity_id=co.ent.id, title="X")
    other_cat = NcCategory.objects.get(entity=co.other, code="product")
    with pytest.raises(ValidationError):
        co.nc(category_id=other_cat.id)
    with pytest.raises(ValidationError):
        co.nc(detected_on=timezone.localdate() + dt.timedelta(days=1))


# RG09 — visibility
def test_rg09_visibility(co):
    nc = co.nc(process_id=co.production.id)
    other = co.nc(actor=co.buyer, process_id=co.purchasing.id)
    assert set(selectors.visible_ncs(co.alice)) == {nc}
    assert nc in selectors.visible_ncs(co.plant_viewer) and other not in selectors.visible_ncs(co.plant_viewer)
    assert set(selectors.visible_ncs(co.manager)) == {nc, other}
    assert not selectors.visible_ncs(co.outsider).filter(entity=co.ent).exists()
    assert not selectors.visible_ncs(co.bob).exists()
    action(co, analysed(co, nc))
    assert nc in selectors.visible_ncs(co.bob)                        # owner of one of its actions


# F04 / RG02
def test_f04_analysis_by_owner_only(co):
    nc = co.nc(process_id=co.purchasing.id)
    with pytest.raises(PermissionDenied):
        ncs.start_analysis(actor=co.alice, nc=nc)
    nc = ncs.start_analysis(actor=co.buyer, nc=nc)
    assert nc.status == S.ANALYSIS
    with pytest.raises(InvalidTransition):
        ncs.start_analysis(actor=co.buyer, nc=nc)
    nc = ncs.update_analysis(actor=co.buyer, nc=nc, changes={
        "analysis_method": "ishikawa", "causes_5m": ["machine", "method"], "disposition": "rework",
        "root_cause": "Fournisseur non qualifié"})
    assert nc.causes_5m == ["machine", "method"]
    with pytest.raises(ValidationError):
        ncs.update_analysis(actor=co.buyer, nc=nc, changes={"causes_5m": ["luck"]})
    with pytest.raises(PermissionDenied):                              # owner change needs manage
        ncs.update_analysis(actor=co.buyer, nc=nc, changes={"owner_id": co.alice.pk})


def test_rg02_major_needs_root_cause_before_actions_minor_does_not(co):
    major = co.nc(category_id=co.product.id)
    with pytest.raises(ValidationError):
        action(co, major)
    action(co, analysed(co, major))
    minor = co.nc(category_id=co.service.id)
    action(co, minor)
    minor.refresh_from_db()
    assert minor.status == S.IN_TREATMENT


def test_p03_threshold_is_a_parameter(co):
    set_setting("quality", "analysis.required_from", "critical", actor=co.manager, target_id=co.ent.id)
    action(co, co.nc(category_id=co.product.id))                       # major is now allowed without analysis


# F05–F07 — full cycle, RG03–RG05
def test_full_cycle_rg03_rg04_rg05(co, django_capture_on_commit_callbacks):
    nc = analysed(co, co.nc(category_id=co.product.id))
    a = action(co, nc)
    nc.refresh_from_db()
    assert nc.status == S.IN_TREATMENT and a.number.startswith("AC-")
    assert a.due_on == timezone.localdate() + dt.timedelta(days=30)   # RG08
    acts.start_action(actor=co.bob, action=a)
    with pytest.raises(ValidationError):
        acts.complete_action(actor=co.bob, action=a, result=" ")
    with mock.patch("modules.quality.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        acts.complete_action(actor=co.bob, action=a, result="Capsuleuse recalibrée, 200 bouteilles contrôlées")
    nc.refresh_from_db()
    assert nc.status == S.TO_VERIFY                                    # RG03
    events = [c.args[0] for c in pub.call_args_list]
    assert "quality.nc_to_verify" in events
    to_verify = next(c.args[1] for c in pub.call_args_list if c.args[0] == "quality.nc_to_verify")
    assert set(to_verify["recipient_ids"]) == {co.manager.pk, co.verifier.pk}
    a.refresh_from_db()
    with pytest.raises(PermissionDenied):                              # RG04
        acts.verify_action(actor=co.bob, action=a, effective=True, comment="ok")
    # ineffective → back to treatment, a new action is needed (RG05)
    acts.verify_action(actor=co.verifier, action=a, effective=False, comment="Défaut réapparu le lendemain")
    nc.refresh_from_db()
    assert nc.status == S.IN_TREATMENT
    b = action(co, nc, title="Changer les mandrins")
    acts.complete_action(actor=co.bob, action=b, result="Mandrins changés")
    nc.refresh_from_db()
    assert nc.status == S.TO_VERIFY
    acts.verify_action(actor=co.verifier, action=b, effective=True, comment="Aucun défaut sur 3 semaines")
    nc.refresh_from_db()
    assert nc.status == S.CLOSED and nc.closed_at
    with pytest.raises(InvalidTransition):                             # RG06 frozen
        ncs.update_analysis(actor=co.manager, nc=nc, changes={"title": "X"})


def test_rg04_owner_who_is_verifier_cannot_verify_own_action(co):
    nc = analysed(co, co.nc(category_id=co.product.id))
    a = action(co, nc, owner=co.verifier)
    acts.complete_action(actor=co.verifier, action=a, result="Fait")
    with pytest.raises(PermissionDenied):
        acts.verify_action(actor=co.verifier, action=a, effective=True, comment="ok")
    assert "verify" not in selectors.action_allowed_actions(co.verifier, a)
    assert "verify" in selectors.action_allowed_actions(co.manager, Action.objects.get(pk=a.pk))


def test_cancelled_action_does_not_block_verification(co):
    nc = analysed(co, co.nc(category_id=co.product.id))
    a, b = action(co, nc), action(co, nc, title="Former l'équipe")
    acts.cancel_action(actor=co.manager, action=b, reason="Inutile")
    acts.complete_action(actor=co.bob, action=a, result="Fait")
    nc.refresh_from_db()
    assert nc.status == S.TO_VERIFY


def test_others_cannot_run_an_action(co):
    a = action(co, analysed(co, co.nc(category_id=co.product.id)))
    with pytest.raises(PermissionDenied):
        acts.complete_action(actor=co.buyer, action=a, result="x")


def test_corrective_action_needs_an_nc_and_valid_owner(co):
    with pytest.raises(ValidationError):
        acts.create_action(actor=co.manager, entity_id=co.ent.id, title="X", owner_id=co.bob.pk)
    with pytest.raises(ValidationError):
        action(co, co.nc(category_id=co.service.id), owner=co.outsider)
    with pytest.raises(ValidationError):
        action(co, co.nc(category_id=co.service.id), due_on=timezone.localdate() - dt.timedelta(days=1))
    imp = acts.create_action(actor=co.manager, entity_id=co.ent.id, title="Tableau de suivi", owner_id=co.bob.pk,
                             kind="improvement")
    assert imp.nonconformity is None
    with pytest.raises(PermissionDenied):
        acts.create_action(actor=co.alice, entity_id=co.ent.id, title="X", owner_id=co.bob.pk, kind="preventive")


def test_p05_task_created_and_completed(co):
    pytest.importorskip("modules.tasks.models")
    from modules.tasks.models import Task
    set_setting("quality", "action.create_task", True, actor=co.manager, target_id=co.ent.id)
    a = action(co, analysed(co, co.nc(category_id=co.product.id)))
    assert a.task_id and Task.objects.get(pk=a.task_id).assignee_id == co.bob.pk
    acts.complete_action(actor=co.bob, action=a, result="Fait")
    assert Task.objects.get(pk=a.task_id).status not in Task.OPEN


# F07 / P06 — close minor
def test_f07_close_minor_with_correction(co):
    nc = co.nc(category_id=co.service.id)
    with pytest.raises(ValidationError):
        ncs.close_minor(actor=co.manager, nc=nc)
    nc = ncs.update_analysis(actor=co.manager, nc=nc, changes={"correction": "Client rappelé, excuses"})
    with pytest.raises(PermissionDenied):
        ncs.close_minor(actor=co.alice, nc=nc)
    assert ncs.close_minor(actor=co.manager, nc=nc).status == S.CLOSED
    major = co.nc(category_id=co.product.id)
    with pytest.raises(InvalidTransition):
        ncs.close_minor(actor=co.manager, nc=major)
    set_setting("quality", "nc.close_minor_without_action", False, actor=co.manager, target_id=co.ent.id)
    minor = ncs.update_analysis(actor=co.manager, nc=co.nc(category_id=co.service.id), changes={"correction": "x"})
    with pytest.raises(ValidationError):
        ncs.close_minor(actor=co.manager, nc=minor)


# F08 — cancel
def test_f08_cancel_needs_reason_and_cancels_open_actions(co):
    nc = analysed(co, co.nc(category_id=co.product.id))
    a = action(co, nc)
    with pytest.raises(ValidationError):
        ncs.cancel_nonconformity(actor=co.manager, nc=nc, reason="")
    with pytest.raises(PermissionDenied):
        ncs.cancel_nonconformity(actor=co.alice, nc=nc, reason="Doublon")
    nc = ncs.cancel_nonconformity(actor=co.manager, nc=nc, reason="Doublon de NC-0001")
    a.refresh_from_db()
    assert nc.status == S.CANCELLED and a.status == Action.Status.CANCELLED
    with pytest.raises(InvalidTransition):
        ncs.cancel_nonconformity(actor=co.manager, nc=nc, reason="x")


# F10 — reminders
def test_f10_overdue_reminders_every_p07_days(co, django_capture_on_commit_callbacks):
    a = action(co, analysed(co, co.nc(category_id=co.product.id)))
    later = a.due_on + dt.timedelta(days=1)
    with mock.patch("modules.quality.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        assert acts.remind_overdue(today=a.due_on) == 0
        assert acts.remind_overdue(today=later) == 1
        assert acts.remind_overdue(today=later + dt.timedelta(days=3)) == 0
        assert acts.remind_overdue(today=later + dt.timedelta(days=7)) == 1
    assert pub.call_args.args[1]["recipient_ids"] == [co.bob.pk]


# F01, F02 — processes and objectives
def test_f01_processes(co):
    p = processes.create_process(actor=co.manager, entity_id=co.ent.id, code="r03", name="Livraison",
                                 owner_id=co.alice.pk, unit_id=co.plant.id)
    assert p.code == "R03"
    with pytest.raises(ValidationError):
        processes.create_process(actor=co.manager, entity_id=co.ent.id, code="R03", name="Doublon")
    with pytest.raises(PermissionDenied):
        processes.create_process(actor=co.alice, entity_id=co.ent.id, code="X1", name="X")
    assert processes.update_process(actor=co.manager, process=p, changes={"is_active": False}).is_active is False


def test_f02_objectives_and_rg11(co):
    o = processes.create_objective(actor=co.buyer, process=co.purchasing, title="Fournisseurs livrés à l'heure",
                                   target=95, unit_label="%")
    with pytest.raises(PermissionDenied):
        processes.create_objective(actor=co.alice, process=co.purchasing, title="X", target=1)
    end = dt.date(2026, 11, 30)
    processes.record_measurement(actor=co.buyer, objective=o, period_end=end, value=92)
    m = processes.record_measurement(actor=co.buyer, objective=o, period_end=end, value=96)   # correction
    assert o.measurements.count() == 1 and m.value == 96
    assert o.achieved(m.value) is True
    down = processes.create_objective(actor=co.manager, process=co.production, title="Taux de rebut",
                                      target=2, direction="down")
    assert down.achieved(3) is False and down.achieved(2) is True
    row = next(r for r in selectors.report_objectives(co.ent.id) if r["objective"] == o.title)
    assert row["achieved"] is True


# F09 — management review, RG10
def test_f09_review_freezes_inputs_and_decisions_become_actions(co):
    co.nc(source="customer", customer="Client A")
    year = timezone.localdate().year
    r = reviews.create_review(actor=co.manager, entity_id=co.ent.id, title=f"Revue {year}",
                              held_on=timezone.localdate(), period_start=dt.date(year, 1, 1),
                              period_end=timezone.localdate())
    assert reviews.inputs_of(r)["complaints"]["received"] == 1
    with pytest.raises(PermissionDenied):
        reviews.hold_review(actor=co.alice, review=r, conclusions="x")
    r = reviews.hold_review(actor=co.manager, review=r, conclusions="Système efficace ; renforcer les achats.")
    co.nc(source="customer", customer="Client B")
    assert reviews.inputs_of(r)["complaints"]["received"] == 1            # frozen
    with pytest.raises(InvalidTransition):
        reviews.hold_review(actor=co.manager, review=r, conclusions="again")
    d = reviews.add_decision(actor=co.manager, review=r, text="Qualifier deux fournisseurs de capsules",
                             owner_id=co.buyer.pk)
    assert d.action.kind == "improvement" and d.action.owner == co.buyer
    assert reviews.add_decision(actor=co.manager, review=r, text="Maintenir la politique").action is None


# Reports
def test_reports(co):
    nc = analysed(co, co.nc(category_id=co.product.id, cost=120))
    a = action(co, nc)
    acts.complete_action(actor=co.bob, action=a, result="Fait")
    acts.verify_action(actor=co.verifier, action=a, effective=True, comment="ok")
    co.nc(source="customer", customer="Hôtel")
    year_start = dt.date(timezone.localdate().year, 1, 1)
    r = selectors.report_ncs(co.ent.id, year_start, timezone.localdate())
    assert r["created"] == 2 and r["open"] == 1 and r["closed"] == 1 and r["cost"] == "120.00"
    ra = selectors.report_actions(co.ent.id, year_start, timezone.localdate())
    assert ra["effectiveness"] == 100.0


# Defaults
def test_defaults_are_idempotent_and_keep_customisations(co):
    cat = NcCategory.objects.get(entity=co.ent, code="product")
    cat.labels = {"fr": "Produit fini", "en": "Product"}
    cat.save()
    assert defaults.install(co.ent) == {"categories": 0, "processes": 0}
    cat.refresh_from_db()
    assert cat.labels["fr"] == "Produit fini"


def test_configuration_checks(co):
    from modules.quality.settings import has_category, has_verifier, processes_have_owner
    assert has_category(co.ent.id) and has_verifier(co.ent.id)
    assert not processes_have_owner(co.ent.id)                          # default processes have no owner


def test_indicators_compute(co):
    from omni import indicators
    co.nc(source="customer", customer="Client")
    for code in [i.code for i in indicators.all_indicators() if i.module == "quality"]:
        v = indicators.compute(code, entity_id=co.ent.id, period="year")
        assert v.value is None or v.value >= 0, code
    assert indicators.compute("quality.open_nonconformities", entity_id=co.ent.id).value == 1
