"""Display of the applications page: each person's own, kept in their account."""
from __future__ import annotations

import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from omni.testing import UserFactory

URL = "/api/v1/config/home-view"


def client_for(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.mark.django_db
def test_each_person_keeps_their_own_display():
    one, two = UserFactory(), UserFactory()
    assert client_for(one).get(URL).json() == {"view": "category"}
    for view in ("mosaic", "list"):
        assert client_for(one).put(URL, {"view": view}, format="json").json() == {"view": view}
    assert client_for(one).get(URL).json() == {"view": "list"}
    assert client_for(two).get(URL).json() == {"view": "category"}
    assert client_for(one).put(URL, {"view": "neon"}, format="json").status_code == 422
    assert APIClient().get(URL).status_code in (401, 403)


@pytest.mark.django_db
def test_modules_carry_their_presentation_only_on_request():
    token = Token.objects.create(user=UserFactory())
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    assert "description" not in c.get("/api/v1/modules").json()["data"][0]
    rows = {m["name"]: m for m in c.get("/api/v1/modules?details=1").json()["data"]}
    assert rows["accounting"]["description"] and rows["accounting"]["version"]
