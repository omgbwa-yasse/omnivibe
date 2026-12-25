"""Module 4 — localisation context: BCP 47 tag, cascade organisation → entity → user, direction, checks."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from modules.localization.services import context, direction, intl_tag
from omni.core import settings as st
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder


@pytest.fixture
def org(db):
    entity = EntityFactory(country="CM", currency="XAF")
    user = holder(PositionFactory(unit=UnitFactory(entity=entity)))
    root = UserFactory(is_superuser=True)
    return type("Org", (), dict(entity=entity, user=user, root=root))


def test_defaults_follow_the_entity_country(org, settings):
    c = context(org.entity.pk)
    assert c["intl"] == "fr-CM-u-ca-gregory-nu-latn-hc-h23"
    assert (c["direction"], c["first_day"], c["currency"], c["measurement"]) == ("ltr", 1, "XAF", "metric")
    assert c["timezone"] == settings.TIME_ZONE


def test_entity_and_user_preferences(org):
    e = org.entity.pk
    for key, value in (("region", "sa"), ("calendar", "islamic-umalqura"), ("numbering", "arab"),
                       ("week_start", "saturday"), ("timezone", "Asia/Riyadh"), ("hour_cycle", "h12")):
        st.set_setting("localization", key, value, actor=org.root, target_id=e)
    st.set_setting("localization", "language", "en", actor=org.user, level="user", target_id=org.user.pk)
    st.set_setting("localization", "calendar", "gregory", actor=org.user, level="user", target_id=org.user.pk)
    entity_view = context(e)
    assert entity_view["intl"] == "fr-SA-u-ca-islamic-umalqura-nu-arab-hc-h12"
    assert entity_view["first_day"] == 6 and entity_view["timezone"] == "Asia/Riyadh"
    mine = context(e, org.user)
    assert mine["intl"] == "en-SA-u-ca-gregory-nu-arab-hc-h12" and mine["language"] == "en"


def test_direction_and_tag():
    assert direction("ar") == "rtl" and direction("he-IL") == "rtl" and direction("fr") == "ltr"
    assert intl_tag(language="en", region="", calendar="persian", numbering="latn", hour_cycle="h23") == \
        "en-u-ca-persian-nu-latn-hc-h23"


def test_checks_and_calendar_fallback(org):
    from modules.calendar.settings import timezone_name
    from modules.localization.settings import region_valid, timezone_valid
    e = org.entity.pk
    assert timezone_valid(e) and region_valid(e)
    st.set_setting("localization", "timezone", "Africa/Lagos", actor=org.root, target_id=e)
    assert timezone_name(e) == "Africa/Lagos"                      # calendar P11 blank → module 4
    st.set_setting("calendar", "timezone", "Africa/Douala", actor=org.root, target_id=e)
    assert timezone_name(e) == "Africa/Douala"                     # the module's own setting wins
    st.set_setting("localization", "timezone", "Mars/Olympus", actor=org.root, target_id=e)
    assert not timezone_valid(e) and context(e)["timezone"] != "Mars/Olympus"


def test_api(org):
    c = APIClient()
    c.force_authenticate(org.user)
    r = c.get(f"/api/v1/localization/context?entity={org.entity.pk}")
    assert r.status_code == 200 and r.json()["intl"].startswith("fr-CM")
    assert c.get(f"/api/v1/localization/context?entity={EntityFactory().pk}").status_code == 404
    assert c.get("/api/v1/localization/context").status_code == 422
