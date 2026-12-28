"""Platform icon style: read by everyone signed in, set only by a super administrator."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from omni.testing import UserFactory

URL = "/api/v1/config/icon-style"


def client_for(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.mark.django_db
def test_default_is_realistic_and_only_superuser_changes_it():
    user, admin = UserFactory(), UserFactory(is_superuser=True)
    assert client_for(user).get(URL).json() == {"style": "realistic", "can_edit": False}
    assert client_for(user).put(URL, {"style": "flat"}, format="json").status_code == 403
    assert client_for(admin).put(URL, {"style": "pastel"}, format="json").json()["style"] == "pastel"
    assert client_for(user).get(URL).json()["style"] == "pastel"
    assert client_for(admin).put(URL, {"style": "neon"}, format="json").status_code == 422
