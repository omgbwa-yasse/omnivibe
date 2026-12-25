"""Acceptance criteria of docs/02-fonctionnalites.md, named after F and RG codes."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from unittest import mock

import pytest
from django.core.exceptions import ValidationError

from modules.dashboards import defaults, selectors
from modules.dashboards.models import Dashboard, IndicatorAlert, Snapshot
from modules.dashboards.services import alerts, boards, daily
from modules.dashboards.services.render import render_dashboard, tone
from omni import indicators
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

TODAY = dt.date(2026, 12, 21)


def board(org, user=None, **share):
    d = boards.create_dashboard(actor=user or org.manager, entity_id=org.ent.id, name="Pilotage")
    if share:
        d = boards.share_dashboard(actor=user or org.manager, dashboard=d, **share)
    return d


# F01 / RG01 — catalogue
def test_f01_catalogue_lists_only_indicators_the_reader_may_see(org):
    assert "test.backlog" in [i.code for i in indicators.visible(org.manager, org.ent.id)]
    assert "test.backlog" not in [i.code for i in indicators.visible(org.employee, org.ent.id)]
    assert "test.sales" in [i.code for i in indicators.visible(org.employee, org.ent.id)]


def test_rg01_compute_refuses_a_reader_without_the_right(org):
    with pytest.raises(PermissionError):
        indicators.compute("test.backlog", entity_id=org.ent.id, user=org.employee)


def test_rg01_unit_scoped_grant_does_not_see_entity_aggregates(org):
    assert not indicators.can_see(org.clerk, indicators.get("test.sales"), org.ent.id)


# F02 / RG03
def test_f02_create_and_rename(org):
    d = board(org)
    assert d.owner == org.manager and d.visibility == "private"
    assert boards.rename_dashboard(actor=org.manager, dashboard=d, name="Suivi").name == "Suivi"
    with pytest.raises(ValidationError):
        boards.rename_dashboard(actor=org.manager, dashboard=d, name="  ")


def test_rg03_only_owner_or_manage_shared_edits_a_shared_dashboard(org):
    d = board(org, visibility="entity")
    with pytest.raises(PermissionDenied):
        boards.rename_dashboard(actor=org.employee, dashboard=d, name="X")
    assert boards.rename_dashboard(actor=org.boss, dashboard=d, name="Direction").name == "Direction"


def test_f02_shared_dashboard_cannot_be_deleted_private_one_can(org):
    shared = board(org, visibility="entity")
    with pytest.raises(PermissionDenied):
        boards.delete_dashboard(actor=org.manager, dashboard=shared)
    private = board(org)
    boards.delete_dashboard(actor=org.manager, dashboard=private)
    assert not Dashboard.objects.filter(pk=private.pk).exists()


def test_rg08_archive_removes_entity_default_and_locks_widgets(org):
    d = board(org, user=org.boss, visibility="entity", entity_default=True)
    d = boards.archive_dashboard(actor=org.boss, dashboard=d)
    assert d.archived_at and not d.is_entity_default
    assert not selectors.visible_dashboards(org.employee, org.ent.id).filter(pk=d.pk).exists()
    with pytest.raises(ValidationError):
        boards.add_widget(actor=org.boss, dashboard=d, indicator="test.sales")
    assert boards.restore_dashboard(actor=org.boss, dashboard=d).archived_at is None


# F03 / RG02 / RG05
def test_rg02_unknown_indicator_or_shape_refused(org):
    d = board(org)
    with pytest.raises(ValidationError):
        boards.add_widget(actor=org.manager, dashboard=d, indicator="nope.nothing")
    with pytest.raises(ValidationError):
        boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales", shape="table")


def test_rg01_cannot_add_an_indicator_one_may_not_see(org):
    d = board(org, user=org.employee)
    with pytest.raises(PermissionDenied):
        boards.add_widget(actor=org.employee, dashboard=d, indicator="test.backlog")


def test_rg05_max_widgets_per_dashboard(org):
    set_setting("dashboards", "widgets.max_per_dashboard", 2, actor=org.boss, target_id=org.ent.id)
    d = board(org)
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.backlog")
    with pytest.raises(ValidationError):
        boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")


def test_f03_update_and_reorder(org):
    d = board(org)
    a = boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")
    b = boards.add_widget(actor=org.manager, dashboard=d, indicator="test.backlog", shape="bar", width=2)
    assert boards.update_widget(actor=org.manager, widget=a, changes={"width": 3, "title": "CA"}).width == 3
    boards.reorder_widgets(actor=org.manager, dashboard=d, ids=[str(b.id), str(a.id)])
    assert [w.indicator for w in d.widgets.all()] == ["test.backlog", "test.sales"]
    with pytest.raises(ValidationError):
        boards.reorder_widgets(actor=org.manager, dashboard=d, ids=[str(a.id)])


# F04 / RG01 / RG04 / RG06
def test_f04_shared_widget_is_restricted_for_a_reader_without_the_right(org):
    d = board(org, visibility="entity")
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.backlog")
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")
    seen = {w["indicator"]: w for w in render_dashboard(d, org.employee, TODAY)}
    assert seen["test.backlog"]["status"] == "restricted" and seen["test.backlog"]["value"] is None
    assert seen["test.sales"]["value"] == Decimal(10)
    assert {w["indicator"]: w for w in render_dashboard(d, org.manager, TODAY)}["test.backlog"]["value"] == 5


def test_rg06_a_failing_indicator_does_not_break_the_dashboard(org, test_indicators):
    d = board(org)
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.backlog")
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")
    test_indicators["fail"] = True
    out = render_dashboard(d, org.manager, TODAY)
    assert [w["status"] for w in out] == ["error", "ok"]


def test_f04_uninstalled_indicator_shows_unknown(org):
    d = board(org)
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")
    indicators.unregister("test.sales")
    assert render_dashboard(d, org.manager, TODAY)[0]["status"] == "unknown"


@pytest.mark.parametrize("value,direction,kw,expected", [
    (5, "down", {"alert_at": 5}, "danger"),
    (4, "down", {"warn_at": 3, "alert_at": 6}, "warning"),
    (2, "down", {"target": 2, "warn_at": 3}, "success"),
    (80, "up", {"target": 90, "alert_at": 50}, "neutral"),
    (95, "up", {"target": 90}, "success"),
    (40, "up", {"alert_at": 50}, "danger"),
    (None, "up", {"target": 1}, "neutral"),
])
def test_rg04_tone(value, direction, kw, expected):
    kw = {k: Decimal(v) for k, v in kw.items()}
    assert tone(None if value is None else Decimal(value), direction=direction, **kw) == expected


def test_f07_trend_of_a_flow_is_the_previous_period(org, test_indicators):
    d = board(org)
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales", shape="trend", period="7d")
    test_indicators["flow"] = {TODAY - dt.timedelta(days=6): 12, TODAY - dt.timedelta(days=13): 8}
    w = render_dashboard(d, org.manager, TODAY)[0]
    assert (w["value"], w["previous"]) == (12, 8)


def test_f07_trend_of_a_stock_comes_from_the_snapshot_before_the_period(org):
    d = board(org)
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.backlog", shape="trend", period="7d")
    Snapshot.objects.create(entity=org.ent, indicator="test.backlog", day=TODAY - dt.timedelta(days=7), value=9)
    w = render_dashboard(d, org.manager, TODAY)[0]
    assert (w["value"], w["previous"]) == (5, 9)


# F05 — sharing and copy
def test_f05_unit_share_reaches_sub_units_only(org):
    d = board(org, user=org.boss, visibility="unit", unit_id=org.direction.id)
    assert selectors.can_see(org.employee, d)          # IT is a sub-unit of the direction
    assert not selectors.can_see(org.clerk, d)         # HR is not


def test_f05_share_needs_the_right(org):
    d = board(org, user=org.employee)
    with pytest.raises(PermissionDenied):
        boards.share_dashboard(actor=org.employee, dashboard=d, visibility="entity")


def test_f05_entity_default_is_unique_and_must_be_shared_with_the_entity(org):
    a = board(org, user=org.boss, visibility="entity", entity_default=True)
    b = board(org, user=org.boss, visibility="entity", entity_default=True)
    a.refresh_from_db()
    assert b.is_entity_default and not a.is_entity_default
    with pytest.raises(ValidationError):
        board(org, user=org.boss, visibility="unit", unit_id=org.it.id, entity_default=True)


def test_f05_copy_makes_a_private_copy(org):
    d = board(org, visibility="entity")
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales", width=2)
    c = boards.copy_dashboard(actor=org.employee, dashboard=d)
    assert c.owner == org.employee and c.visibility == "private"
    assert list(c.widgets.values_list("indicator", "width")) == [("test.sales", 2)]


def test_private_dashboards_stay_private_and_entities_are_isolated(org):
    d = board(org)
    assert not selectors.can_see(org.employee, d)
    assert not selectors.can_see(org.outsider, board(org, visibility="entity"))
    assert selectors.visible_dashboards(org.outsider, org.ent.id).count() == 0


# F06
def test_f06_home_personal_then_entity_default_then_own(org):
    assert selectors.home(org.employee, org.ent.id) is None
    mine = board(org, user=org.employee)
    assert selectors.home(org.employee, org.ent.id) == mine
    default = board(org, user=org.boss, visibility="entity", entity_default=True)
    assert selectors.home(org.employee, org.ent.id) == default
    boards.set_default(actor=org.employee, dashboard=mine)
    assert selectors.home(org.employee, org.ent.id) == mine


# F07 — snapshots
def test_f07_snapshots_are_idempotent_and_purged(org, test_indicators):
    d = board(org)
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.backlog")
    assert daily.take_snapshots(org.ent.id, TODAY) == 1
    test_indicators["stock"] = 7
    daily.take_snapshots(org.ent.id, TODAY)
    assert Snapshot.objects.get(indicator="test.backlog", day=TODAY).value == 7
    Snapshot.objects.create(entity=org.ent, indicator="test.backlog", day=TODAY - dt.timedelta(days=800), value=1)
    assert daily.purge(org.ent.id, TODAY) == 1


def test_p02_snapshots_can_be_switched_off(org):
    set_setting("dashboards", "snapshots.enabled", False, actor=org.boss, target_id=org.ent.id)
    boards.add_widget(actor=org.manager, dashboard=board(org), indicator="test.backlog")
    assert daily.take_snapshots(org.ent.id, TODAY) == 0


# F08 / RG07 — alerts
def test_f08_alert_fires_once_when_crossed_and_rearms(org, test_indicators, django_capture_on_commit_callbacks):
    a = alerts.create_alert(actor=org.manager, entity_id=org.ent.id, indicator="test.backlog", operator="gte",
                            threshold=6, recipient_ids=[org.manager.pk, org.employee.pk])
    with mock.patch("modules.dashboards.events.bus.publish") as pub, \
            django_capture_on_commit_callbacks(execute=True):
        assert daily.evaluate_alerts(org.ent.id, TODAY) == 0          # 5 < 6
        test_indicators["stock"] = 8
        assert daily.evaluate_alerts(org.ent.id, TODAY) == 1
        assert daily.evaluate_alerts(org.ent.id, TODAY) == 0          # still true: no repeat
        test_indicators["stock"] = 2
        daily.evaluate_alerts(org.ent.id, TODAY)
        test_indicators["stock"] = 9
        assert daily.evaluate_alerts(org.ent.id, TODAY) == 1
    assert pub.call_count == 2
    payload = pub.call_args.args[1]
    assert payload["recipient_ids"] == [org.manager.pk]               # the employee may not see the value
    a.refresh_from_db()
    assert a.triggered and a.last_value == 9


def test_f08_alert_needs_the_rights(org):
    with pytest.raises(PermissionDenied):
        alerts.create_alert(actor=org.employee, entity_id=org.ent.id, indicator="test.sales", operator="gt",
                            threshold=1)
    with pytest.raises(ValidationError):
        alerts.create_alert(actor=org.manager, entity_id=org.ent.id, indicator="test.backlog", operator="gt",
                            threshold=1, recipient_ids=[org.outsider.pk])


def test_f08_owner_deactivates_others_cannot(org):
    a = alerts.create_alert(actor=org.manager, entity_id=org.ent.id, indicator="test.backlog", operator="gt",
                            threshold=1)
    with pytest.raises(PermissionDenied):
        alerts.set_alert_active(actor=org.employee, alert=a, active=False)
    assert not alerts.set_alert_active(actor=org.manager, alert=a, active=False).is_active
    alerts.delete_alert(actor=org.boss, alert=a)                     # admin
    assert not IndicatorAlert.objects.exists()


# F10 — defaults
def test_f10_defaults_are_idempotent_and_keep_customisations(org):
    first = defaults.install(org.ent, org.boss)
    d = Dashboard.objects.get(entity=org.ent, code="direction")
    assert first["dashboards"] == 1 and first["widgets"] >= 2 and d.is_entity_default
    d.widgets.filter(indicator="test.sales").delete()
    assert defaults.install(org.ent, org.boss) == {"dashboards": 0, "widgets": 0}
    assert not d.widgets.filter(indicator="test.sales").exists()


def test_c02_default_dashboard_check(org):
    from modules.dashboards.settings import has_default, has_indicators
    assert has_indicators(org.ent.id)
    assert not has_default(org.ent.id)
    defaults.install(org.ent, org.boss)
    assert has_default(org.ent.id)


@pytest.mark.parametrize("period", ["today", "7d", "year"])
def test_every_published_indicator_computes_on_an_entity(org, period):
    """Contract of omni/indicators.py for the real providers (35, 134): no error, a number or None."""
    codes = [i.code for i in indicators.all_indicators() if not i.code.startswith("test.")]
    assert {"helpdesk.open_tickets", "maintenance.open_work_orders"} <= set(codes)
    for code in codes:
        v = indicators.compute(code, entity_id=org.ent.id, period=period, today=TODAY)
        assert v.value is None or isinstance(v.value, (int, float, Decimal)), code
