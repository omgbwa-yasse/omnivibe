"""Sanctions lists: the three official formats, replacement, kept list on failure, screening of transfers."""
from __future__ import annotations

from unittest import mock

import pytest
from rest_framework.test import APIClient

from addons.aml_sanctions_feed import parsers
from addons.aml_sanctions_feed import services as s
from addons.aml_sanctions_feed.providers import DEMO
from country_packs.compliance_aml import services as aml
from country_packs.compliance_aml.models import WatchlistEntry
from omni.core.settings import set_setting
from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def ctx(db):
    return type("Ctx", (), {"entity": EntityFactory(), "boss": UserFactory(is_superuser=True)})


def test_parsers_read_the_three_formats():
    un = list(parsers.un(DEMO["un"]))
    assert un[0]["name"] == "ZORAN FICTIVOV" and un[0]["aliases"] == ["Zoran Fiktivov"]
    assert str(un[0]["birth_date"]) == "1971-03-14" and len(un) == 3
    eu = list(parsers.eu(DEMO["eu"]))
    assert eu[0]["name"] == "Karl Musterbeispiel" and eu[0]["country"] == "XX" and eu[0]["aliases"] == ["Karl Muster"]
    ofac = list(parsers.ofac(DEMO["ofac"]))
    assert ofac[0]["name"] == "Johnny SAMPLEMAN" and ofac[0]["aliases"] == ["John SAMPLE"]
    with pytest.raises(parsers.ParseError):
        list(parsers.un(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x>&a;</x>'))


def test_update_then_screening_finds_the_names(ctx):
    done = s.update_entity(ctx.entity.pk)
    assert [u.status for u in done] == ["ok", "ok", "ok"]
    assert WatchlistEntry.objects.filter(entity=ctx.entity).count() == 7
    hits = aml.screen_name(entity_id=ctx.entity.pk, name="Zoran Fiktivov")
    assert hits and hits[0]["list"] == "un"
    assert aml.screen_name(entity_id=ctx.entity.pk, name="Musterbeispiel Karl")[0]["list"] == "eu"
    again = s.update(ctx.entity.pk, "un")
    assert again.added == 0 and again.removed == 0 and again.entries == 3


def test_failed_download_keeps_the_previous_list(ctx):
    s.update(ctx.entity.pk, "un")
    set_setting("aml_sanctions_feed", "provider", "official", actor=ctx.boss, target_id=ctx.entity.pk)
    with mock.patch("addons.aml_sanctions_feed.providers.requests.get", side_effect=OSError("down")):
        u = s.update(ctx.entity.pk, "un")
    assert u.status == "error" and WatchlistEntry.objects.filter(watchlist__code="un").count() == 3
    u = s.update(ctx.entity.pk, "eu")             # no token
    assert u.status == "error" and "OMNI_EU_FSF_TOKEN" in u.error


def test_api_lists_update_screen_and_rights(ctx):
    http = APIClient()
    http.force_authenticate(ctx.boss)
    r = http.post("/api/v1/aml_sanctions_feed/update", {"entity": ctx.entity.pk}, format="json")
    assert r.status_code == 200 and r.json()["updated"] == ["un", "eu", "ofac"]
    lists = http.get(f"/api/v1/aml_sanctions_feed/lists?entity={ctx.entity.pk}").json()["lists"]
    assert {x["code"]: x["entries"] for x in lists} == {"un": 3, "eu": 2, "ofac": 2}
    hits = http.get(f"/api/v1/aml_sanctions_feed/screen?entity={ctx.entity.pk}&name=SAMPLEMAN Johnny").json()["items"]
    assert hits[0]["list"] == "ofac"
    stranger = APIClient()
    stranger.force_authenticate(UserFactory())
    assert stranger.post("/api/v1/aml_sanctions_feed/update", {"entity": ctx.entity.pk}, format="json").status_code == 403  # noqa: E501
