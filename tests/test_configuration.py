"""Core configuration engine: parameters (cascade, imposed, lock, rights), sequences, checks, transport.

Module 116 is the reference user of the engine (P01–P03, C01–C02).
"""
from __future__ import annotations

import datetime as dt

import pytest
import yaml
from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework.test import APIClient

from modules.correspondence import permissions as P
from modules.correspondence.services import mail as mail_svc
from omni.core import configuration, sequences
from omni.core import settings as st
from omni.core.models import AuditLog, SettingValue
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, contact, holder

M = "correspondence"
DAYS = "deadline.default_days"
PATTERN = "numbering.incoming_pattern"


@pytest.fixture(autouse=True)
def english():
    """Messages are asserted in English (the source language)."""
    from django.utils import translation
    with translation.override("en"):
        yield


@pytest.fixture
def org(db):
    hall = EntityFactory(name="Mairie", code="DLA1")
    sister = EntityFactory(name="Mairie 2", organisation=hall.organisation)
    unit = UnitFactory(entity=hall)
    admin = holder(PositionFactory(unit=unit), P.ADMIN, P.VIEW, P.ADD)
    clerk = holder(PositionFactory(unit=unit), P.VIEW, P.ADD)
    root = UserFactory(is_superuser=True)
    return type("Org", (), dict(hall=hall, sister=sister, unit=unit, admin=admin, clerk=clerk, root=root))


# ── Parameters ───────────────────────────────────────────────────────────────────────────────
def test_default_then_cascade_organisation_entity(org):
    assert st.resolve(M, DAYS, entity=org.hall) == st.Resolved(15, "default", False)
    st.set_setting(M, DAYS, 30, actor=org.root, level="organisation", target_id=org.hall.organisation_id)
    assert st.resolve(M, DAYS, entity=org.sister) == st.Resolved(30, "organisation", False)
    st.set_setting(M, DAYS, "8", actor=org.admin, target_id=org.hall.pk)           # typed: "8" → 8
    assert st.get_setting(M, DAYS, entity=org.hall) == 8
    assert st.get_setting(M, DAYS, entity=org.sister) == 30                        # other entity untouched


def test_imposed_value_wins_over_closer_levels(org):
    st.set_setting(M, DAYS, 8, actor=org.admin, target_id=org.hall.pk)
    st.set_setting(M, DAYS, 21, actor=org.root, level="organisation", target_id=org.hall.organisation_id,
                   imposed=True)
    assert st.resolve(M, DAYS, entity=org.hall) == st.Resolved(21, "organisation", True)


def test_reset_goes_back_to_inherited(org):
    st.set_setting(M, DAYS, 8, actor=org.admin, target_id=org.hall.pk)
    st.reset_setting(M, DAYS, actor=org.admin, target_id=org.hall.pk)
    assert st.resolve(M, DAYS, entity=org.hall).source == "default"
    assert AuditLog.objects.filter(action="setting.reset").count() == 1


def test_validation_level_and_rights(org):
    with pytest.raises(ValidationError):
        st.set_setting(M, DAYS, 400, actor=org.admin, target_id=org.hall.pk)       # max 365
    with pytest.raises(ValidationError):
        st.set_setting(M, DAYS, "abc", actor=org.admin, target_id=org.hall.pk)
    with pytest.raises(ValidationError):
        st.set_setting(M, PATTERN, "IN-{YYYY}", actor=org.admin, target_id=org.hall.pk)   # no {SEQ}
    with pytest.raises(ValidationError):
        st.set_setting(M, PATTERN, "X", actor=org.root, level="organisation",        # not an allowed level
                       target_id=org.hall.organisation_id)
    with pytest.raises(PermissionDenied):
        st.set_setting(M, DAYS, 5, actor=org.clerk, target_id=org.hall.pk)
    with pytest.raises(PermissionDenied):
        st.set_setting(M, DAYS, 5, actor=org.admin, level="organisation", target_id=org.hall.organisation_id)
    with pytest.raises(LookupError):
        st.get_setting(M, "nope", entity=org.hall)


def test_change_is_audited_with_old_and_new(org):
    st.set_setting(M, DAYS, 8, actor=org.admin, target_id=org.hall.pk)
    log = AuditLog.objects.get(action="setting.changed")
    assert (log.data["code"], log.data["old"], log.data["new"], log.entity_id) == ("P03", 15, 8, org.hall.pk)


def test_cache_is_invalidated_on_write(org):
    assert st.get_setting(M, DAYS, entity=org.hall) == 15
    st.set_setting(M, DAYS, 9, actor=org.admin, target_id=org.hall.pk)
    assert st.get_setting(M, DAYS, entity=org.hall) == 9


def test_pattern_locked_after_first_mail_of_the_year(org):
    st.set_setting(M, PATTERN, "CE-{ENTITY}-{YYYY}-{SEQ:4}", actor=org.admin, target_id=org.hall.pk)
    mail = mail_svc.register_mail(actor=org.admin, entity_id=org.hall.pk, direction="in",
                                  correspondent_id=contact(org.hall).pk, subject="Demande")
    assert mail.number == f"CE-DLA1-{mail.date:%Y}-0001"
    assert mail.due_on == mail.date + dt.timedelta(days=15)                       # P03
    with pytest.raises(ValidationError) as e:
        st.set_setting(M, PATTERN, "A-{SEQ}", actor=org.admin, target_id=org.hall.pk)
    assert "locked" in str(e.value)
    st.set_setting(M, PATTERN, "CE-{ENTITY}-{YYYY}-{SEQ:4}", actor=org.admin, target_id=org.hall.pk)  # same value


def test_zero_days_means_no_default_deadline(org):
    st.set_setting(M, DAYS, 0, actor=org.admin, target_id=org.hall.pk)
    mail = mail_svc.register_mail(actor=org.admin, entity_id=org.hall.pk, direction="in",
                                  correspondent_id=contact(org.hall).pk, subject="Demande")
    assert mail.due_on is None


# ── Sequences ────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("pattern,error", [
    ("", "Enter"), ("A-{YYYY}", "{SEQ}"), ("A-{SEQ}-{SEQ}", "exactly once"), ("A-{FOO}-{SEQ}", "Unknown"),
    ("A-{SEQ", "braces"), ("X" * 40 + "{SEQ}", "longer"),
])
def test_invalid_patterns(pattern, error):
    with pytest.raises(ValueError, match=error.replace("{", r"\{").replace("}", r"\}")):
        sequences.validate_pattern(pattern)


def test_render_tokens_reset_and_preview(org):
    on = dt.date(2026, 3, 9)
    kw = dict(name="t.seq", pattern="{ENTITY}/{YY}{MM}/{UNIT}/{TYPE}/{SEQ:3}", entity=org.hall)
    assert sequences.preview(**kw, on=on, unit="SG", type_code="FAC") == "DLA1/2603/SG/FAC/001"
    with transaction.atomic():
        assert sequences.next_number(**kw, on=on, unit="SG", type_code="FAC") == "DLA1/2603/SG/FAC/001"
        assert sequences.next_number(**kw, on=on) == "DLA1/2603///002"
        assert sequences.next_number(**kw, on=dt.date(2027, 1, 1)) == "DLA1/2701///001"     # yearly reset
        assert sequences.next_number(**kw, on=on, reset="monthly") == "DLA1/2603///001"
        assert sequences.next_number(**kw, on=dt.date(2026, 4, 1), reset="monthly") == "DLA1/2604///001"
        assert sequences.next_number(**kw, on=on, reset="never") == "DLA1/2603///001"
    assert sequences.preview(**kw, on=on) == "DLA1/2603///003"


def test_rolled_back_transaction_gives_the_number_back(org):
    kw = dict(name="t.gapless", pattern="N{SEQ}", entity=org.hall, on=dt.date(2026, 1, 1))
    with pytest.raises(RuntimeError):
        with transaction.atomic():
            assert sequences.next_number(**kw) == "N1"
            raise RuntimeError("saving the object failed")
    with transaction.atomic():
        assert sequences.next_number(**kw) == "N1"                                 # no gap


@pytest.mark.django_db(transaction=True)
def test_next_number_requires_a_transaction():
    with pytest.raises(RuntimeError, match="atomic"):
        sequences.next_number(name="t.x", pattern="{SEQ}", entity=EntityFactory(), on=dt.date(2026, 1, 1))


@pytest.mark.django_db(transaction=True)
def test_reads_outside_transactions_are_cached_and_invalidated():
    entity = EntityFactory()
    admin = holder(PositionFactory(unit=UnitFactory(entity=entity)), P.ADMIN)
    assert st.get_setting(M, DAYS, entity=entity) == 15
    SettingValue.objects.create(module=M, key=DAYS, level="entity", target_id=entity.pk, value=3)
    assert st.get_setting(M, DAYS, entity=entity) == 15                 # cached
    st.set_setting(M, DAYS, 4, actor=admin, target_id=entity.pk)
    assert st.get_setting(M, DAYS, entity=entity) == 4                  # invalidated by the write


def test_entity_without_code_uses_its_id(db):
    entity = EntityFactory(code="")
    assert sequences.entity_code(entity) == str(entity.pk)


# ── Configuration checks ─────────────────────────────────────────────────────────────────────
def test_checks_c01_c02(org):
    results = {r.code: r for r in configuration.status(M, org.hall.pk)}
    assert results["C01"].ok and results["C02"].ok and configuration.is_configured(M, org.hall.pk)
    empty = EntityFactory()
    assert not {r.code: r for r in configuration.status(M, empty.pk)}["C01"].ok
    SettingValue.objects.create(module=M, key=PATTERN, level="entity", target_id=org.hall.pk, value="BAD")
    st._bump(M, PATTERN)
    assert not configuration.is_configured(M, org.hall.pk)


# ── API and transport ────────────────────────────────────────────────────────────────────────
def client(user) -> APIClient:
    c = APIClient()
    c.force_authenticate(user)
    return c


def test_api_settings_read_write_reset(org):
    c = client(org.admin)
    rows = {r["key"]: r for r in c.get(f"/api/v1/config/{M}/settings?entity={org.hall.pk}").json()}
    assert rows[DAYS]["value"] == 15 and rows[DAYS]["editable"] and rows[DAYS]["source"] == "default"
    r = c.put(f"/api/v1/config/{M}/settings", {"entity_id": org.hall.pk, "key": DAYS, "value": 400}, format="json")
    assert r.status_code == 422 and DAYS in r.json()["errors"]
    r = c.put(f"/api/v1/config/{M}/settings", {"entity_id": org.hall.pk, "key": DAYS, "value": 7}, format="json")
    assert r.status_code == 200 and r.json()["value"] == 7 and r.json()["overridden"]
    r = c.delete(f"/api/v1/config/{M}/settings?entity={org.hall.pk}&key={DAYS}")
    assert r.json()["source"] == "default"
    assert client(org.clerk).put(f"/api/v1/config/{M}/settings", {"entity_id": org.hall.pk, "key": DAYS,
                                                                   "value": 7}, format="json").status_code == 403
    assert c.get(f"/api/v1/config/{M}/settings?entity={EntityFactory().pk}").status_code == 404  # isolation
    assert c.get(f"/api/v1/config/nope/settings?entity={org.hall.pk}").status_code == 404


def test_api_status_and_sequences(org):
    c = client(org.admin)
    body = c.get(f"/api/v1/config/{M}/status?entity={org.hall.pk}").json()
    assert body["complete"] and [x["code"] for x in body["checks"]] == ["C01", "C02"]
    seqs = {s["name"]: s for s in c.get(f"/api/v1/config/{M}/sequences?entity={org.hall.pk}").json()}
    assert seqs["incoming"]["next"].endswith("-00001") and seqs["outgoing"]["pattern"] == "OUT-{YYYY}-{SEQ:5}"


def test_yaml_round_trip_and_dry_run(org):
    c = client(org.admin)
    st.set_setting(M, DAYS, 9, actor=org.admin, target_id=org.hall.pk)
    exported = yaml.safe_load(c.get(f"/api/v1/config/export?entity={org.hall.pk}").content)
    assert exported == {"omni_config": 1, "entity": "DLA1", "settings": {M: {DAYS: 9}}}

    sister_admin = holder(PositionFactory(unit=UnitFactory(entity=org.sister)), P.ADMIN)
    c2 = client(sister_admin)
    body = yaml.safe_dump(exported).encode()
    r = c2.post(f"/api/v1/config/import?entity={org.sister.pk}&dry_run=1", body, content_type="application/yaml")
    assert r.json()["dry_run"] and all(x["ok"] for x in r.json()["lines"])
    assert st.get_setting(M, DAYS, entity=org.sister) == 15                        # dry run wrote nothing
    r = c2.post(f"/api/v1/config/import?entity={org.sister.pk}", body, content_type="application/yaml")
    assert r.json()["applied"] and st.get_setting(M, DAYS, entity=org.sister) == 9
    assert yaml.safe_load(c2.get(f"/api/v1/config/export?entity={org.sister.pk}").content)["settings"] == \
        exported["settings"]                                                       # identical round trip


def test_import_reports_errors_and_writes_nothing(org):
    c = client(org.admin)
    bad = {"omni_config": 1, "settings": {M: {DAYS: 3, PATTERN: "NO-SEQ"}, "ghost": {"x": 1}}}
    r = c.post(f"/api/v1/config/import?entity={org.hall.pk}", bad, format="json")
    lines = {(x["module"], x["key"]): x for x in r.json()["lines"]}
    assert not r.json()["applied"] and not lines[(M, PATTERN)]["ok"] and not lines[("ghost", "x")]["ok"]
    assert st.get_setting(M, DAYS, entity=org.hall) == 15                          # all or nothing
    assert c.post(f"/api/v1/config/import?entity={org.hall.pk}", {"x": 1}, format="json").status_code == 422


@pytest.mark.parametrize("type_,extra,value,expected", [
    ("boolean", {}, "oui", True), ("boolean", {}, 0, False),
    ("decimal", {"min": 0}, "12.50", "12.50"), ("choice", {"choices": ("a", "b")}, "b", "b"),
    ("multichoice", {"choices": ("a", "b")}, ["a"], ["a"]), ("i18n_text", {}, {"fr": " Bonjour "}, {"fr": "Bonjour"}),
    ("date", {}, "2026-02-01", "2026-02-01"), ("time", {}, "08:30:00", "08:30"), ("json", {}, {"x": 1}, {"x": 1}),
    ("text", {"max": 5}, " abc ", "abc"), ("duration", {"min": 1}, "30", 30),
])
def test_clean_value_types(type_, extra, value, expected):
    spec = st.SettingSpec(module="t", key="k", code="P99", type=type_, default=None, **extra)
    assert st.clean_value(spec, value) == expected


@pytest.mark.parametrize("type_,extra,value", [
    ("decimal", {}, "x"), ("decimal", {"min": 0}, "-1"), ("choice", {"choices": ("a",)}, "z"),
    ("multichoice", {"choices": ("a",)}, ["z"]), ("i18n_text", {}, "plain"), ("date", {}, "31/02"),
    ("time", {}, "25h"), ("text", {"max": 2}, "abcd"), ("integer", {"min": 1}, 0),
])
def test_clean_value_rejects(type_, extra, value):
    spec = st.SettingSpec(module="t", key="k", code="P99", type=type_, default=None, **extra)
    with pytest.raises(ValidationError):
        st.clean_value(spec, value)


def test_user_level_is_personal(org):
    spec = st.spec(M, DAYS)
    assert "user" not in spec.scope
    with pytest.raises(ValidationError):
        st.set_setting(M, DAYS, 3, actor=org.admin, level="user", target_id=org.admin.pk)
