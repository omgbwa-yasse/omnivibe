"""Module 119: distribution rules (RG02, RG03, RG06), reversal (RG05), manual allocation (RG04), reports, rights."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.accounting import services as acc
from modules.analytic import services as svc
from modules.analytic.models import AnalyticLine, Axis
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

from .conftest import D, post_rent


def shares(*pairs):
    return [{"section_id": str(s.pk), "percent": p} for s, p in pairs]


def test_defaults_are_idempotent(a):
    from modules.analytic.defaults import install

    assert install(a.entity.id) == {"axes": 0}
    assert Axis.objects.filter(entity=a.entity).count() == 3


def test_f03_rg02_shares_must_total_100(a):
    with pytest.raises(ValidationError):
        svc.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="62",
                      shares=shares((a.adm, "60"), (a.tech, "30")))
    with pytest.raises(ValidationError):
        svc.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="62",
                      shares=shares((a.adm, "50"), (a.adm, "50")))


def test_a01_rg03_posted_entry_is_distributed_by_rule(a, django_capture_on_commit_callbacks):
    svc.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="62",
                  shares=shares((a.adm, "70"), (a.tech, "30")))
    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity)
    lines = {x.section.code: x for x in AnalyticLine.objects.filter(entry_id=entry.pk).select_related("section")}
    assert lines["adm"].amount == Decimal("70000") and lines["tech"].amount == Decimal("30000")
    assert all(x.source == "rule" and x.account_kind == "expense" for x in lines.values())
    # P01: the supplier line (401) is not distributed
    assert not AnalyticLine.objects.filter(entry_id=entry.pk, account_code="401").exists()


def test_rg03_longest_prefix_wins_and_dates(a, django_capture_on_commit_callbacks):
    svc.save_rule(actor=a.boss, axis=a.axis, name="Charges", account_prefix="6", shares=shares((a.adm, "100")))
    svc.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="622", shares=shares((a.tech, "100")))
    svc.save_rule(actor=a.boss, axis=a.axis, name="Expirée", account_prefix="6221", shares=shares((a.adm, "100")),
                  ends_on=D - dt.timedelta(days=1))
    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity)
    assert AnalyticLine.objects.get(entry_id=entry.pk).section == a.tech


def test_rg06_rounding_goes_to_last_share(a, django_capture_on_commit_callbacks):
    svc.save_rule(actor=a.boss, axis=a.axis, name="Tiers", account_prefix="622",
                  shares=shares((a.adm, "33.3333"), (a.tech, "66.6667")))
    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity, amount="100")
    amounts = sorted(x.amount for x in AnalyticLine.objects.filter(entry_id=entry.pk))
    assert sum(amounts) == Decimal("100") and amounts[0] == Decimal("33.33")


def test_p02_suspense_section_for_mandatory_axis(a, django_capture_on_commit_callbacks):
    svc.save_section(actor=a.boss, axis=a.axis, code="attente", name="À ventiler")
    set_setting("analytic", "distribution.unmatched_section", "attente", actor=a.boss, target_id=a.entity.id)
    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity)
    line = AnalyticLine.objects.get(entry_id=entry.pk)
    assert line.section.code == "attente" and line.source == "suspense"


def test_a02_rg05_reversal_mirrors_lines(a, django_capture_on_commit_callbacks):
    svc.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="62",
                  shares=shares((a.adm, "50"), (a.tech, "50")))
    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity)
    svc.reallocate(actor=a.clerk, entity_id=a.entity.id, journal_line_id=AnalyticLine.objects.filter(
        entry_id=entry.pk).first().journal_line_id, axis=a.axis, shares=shares((a.tech, "100")))
    with django_capture_on_commit_callbacks(execute=True):
        rev = acc.reverse_entry(actor=None, entry=entry, date=D)
    mirrored = AnalyticLine.objects.filter(entry_id=rev.pk)
    assert [(x.section.code, x.amount, x.source) for x in mirrored] == [("tech", Decimal("-100000"), "reversal")]
    totals = {r["code"]: Decimal(r["expense"]) for r in svc.section_totals(a.entity.id, a.axis)}
    assert totals == {"adm": 0, "tech": 0}


def test_f05_rg04_reallocation_replaces_lines(a, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity)
    line_id = entry.lines.get(account__code="622").pk
    assert [x["id"] for x in svc.unallocated(a.entity.id, a.axis, None, None)] == [line_id]
    svc.reallocate(actor=a.clerk, entity_id=a.entity.id, journal_line_id=line_id, axis=a.axis,
                   shares=shares((a.adm, "40"), (a.tech, "60")))
    svc.reallocate(actor=a.clerk, entity_id=a.entity.id, journal_line_id=line_id, axis=a.axis,
                   shares=shares((a.adm, "100")))
    assert [(x.section.code, x.amount, x.source) for x in AnalyticLine.objects.filter(journal_line_id=line_id)] == [
        ("adm", Decimal("100000"), "manual")]
    assert svc.unallocated(a.entity.id, a.axis, None, None) == []


def test_f05_reallocation_refuses_unposted_or_foreign_line(a, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity)
    with pytest.raises(ValidationError):
        svc.reallocate(actor=a.clerk, entity_id=a.entity.id, journal_line_id=999999, axis=a.axis,
                       shares=shares((a.adm, "100")))
    with pytest.raises(PermissionDenied):
        svc.reallocate(actor=a.reader, entity_id=a.entity.id, journal_line_id=entry.lines.first().pk,
                       axis=a.axis, shares=shares((a.adm, "100")))


def test_rg01_section_tree_and_report_rollup(a, django_capture_on_commit_callbacks):
    voirie = svc.save_section(actor=a.boss, axis=a.axis, code="voirie", name="Voirie", parent_id=a.tech.pk)
    with pytest.raises(ValidationError):
        svc.save_section(actor=a.boss, axis=a.axis, code="tech", name="Bouclé", parent_id=voirie.pk, section=a.tech)
    svc.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="622", shares=shares((voirie, "100")))
    svc.save_rule(actor=a.boss, axis=a.axis, name="Ventes", account_prefix="70", shares=shares((voirie, "100")))
    with django_capture_on_commit_callbacks(execute=True):
        post_rent(a.entity, amount="40000")
        acc.post_entry(actor=None, entity_id=a.entity.id, journal_code="VT", date=D, label="Droits de place",
                       lines=[acc.LineIn(account="411", debit="90000", partner_ref="C1", partner_name="Marché"),
                              acc.LineIn(account="701", credit="90000")])
    rows = {r["code"]: r for r in svc.section_totals(a.entity.id, a.axis)}
    assert Decimal(rows["tech"]["result"]) == 50000 and rows["voirie"]["depth"] == 1
    assert Decimal(rows["voirie"]["income"]) == 90000 and Decimal(rows["voirie"]["expense"]) == 40000
    with pytest.raises(ValidationError):
        svc.set_section_active(actor=a.boss, section=a.tech, active=False)       # active child


def test_f06_rebuild_distributes_old_entries_once(a):
    entry = post_rent(a.entity)                                   # no on_commit: like a module installed later
    svc.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="62", shares=shares((a.adm, "100")))
    assert svc.rebuild(actor=a.boss, entity_id=a.entity.id, start=D, end=D) == 1
    assert svc.rebuild(actor=a.boss, entity_id=a.entity.id, start=D, end=D) == 0
    assert AnalyticLine.objects.get(entry_id=entry.pk).section == a.adm


def test_rights_and_isolation(a):
    with pytest.raises(PermissionDenied):
        svc.save_section(actor=a.clerk, axis=a.axis, code="x", name="X")
    with pytest.raises(PermissionDenied):
        svc.save_rule(actor=a.outsider, axis=a.axis, name="X", account_prefix="6", shares=shares((a.adm, "100")))


def test_api_report_and_allocate(a, django_capture_on_commit_callbacks):
    from rest_framework.test import APIClient

    with django_capture_on_commit_callbacks(execute=True):
        entry = post_rent(a.entity)
    client = APIClient()
    client.force_authenticate(a.clerk)
    line_id = entry.lines.get(account__code="622").pk
    r = client.post(f"/api/v1/analytic/journal-lines/{line_id}/allocate",
                    {"entity_id": a.entity.id, "axis": "cost_centers", "shares": shares((a.tech, "100"))},
                    format="json")
    assert r.status_code == 200, r.content
    r = client.get(f"/api/v1/analytic/report?entity={a.entity.id}&axis=cost_centers")
    assert r.status_code == 200
    rows = {x["code"]: x for x in r.json()["rows"]}
    assert Decimal(rows["tech"]["expense"]) == 100000 and r.json()["to_allocate"] == 0
    outsider = APIClient()
    outsider.force_authenticate(a.outsider)
    assert outsider.get(f"/api/v1/analytic/report?entity={a.entity.id}").status_code == 403
