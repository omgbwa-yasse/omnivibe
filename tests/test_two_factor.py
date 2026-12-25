"""Module 2 — TOTP (RFC 6238 vectors), setup, two-step login, replay, recovery codes, lock, disable."""
from __future__ import annotations

import time

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from omni.core import totp
from omni.core.models import AuditLog, TwoFactor
from omni.testing import UserFactory

RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"      # "12345678901234567890" in base32


@pytest.mark.parametrize("t,expected", [(59, "287082"), (1111111109, "081804"), (1234567890, "005924"),
                                        (2000000000, "279037")])
def test_rfc6238_vectors(t, expected):
    assert totp.code_at(RFC_SECRET, t // 30) == expected


def test_verify_window_and_replay():
    now = 1_700_000_000
    code = totp.code_at(RFC_SECRET, now // 30 - 1)
    counter = totp.verify(RFC_SECRET, code, now=now)
    assert counter == now // 30 - 1
    assert totp.verify(RFC_SECRET, code, now=now, last_counter=counter) is None     # no replay
    assert totp.verify(RFC_SECRET, totp.code_at(RFC_SECRET, now // 30 - 3), now=now) is None
    assert totp.verify(RFC_SECRET, "12 34", now=now) is None
    assert "secret=" in totp.otpauth_uri(RFC_SECRET, account="sg")


@pytest.fixture
def user(db):
    cache.clear()
    u = UserFactory(username="sg")
    u.set_password("pass-1234")
    u.save()
    return u


def api(u=None) -> APIClient:
    c = APIClient()
    if u:
        c.force_authenticate(u)
    return c


def now_code(secret: str, offset: int = 0) -> str:
    return totp.code_at(secret, int(time.time()) // 30 + offset)


def enable(u) -> tuple[str, list[str]]:
    secret = api(u).post("/api/v1/auth/2fa/setup").json()["secret"]
    r = api(u).post("/api/v1/auth/2fa/confirm", {"code": now_code(secret)}, format="json")
    assert r.status_code == 200
    return secret, r.json()["recovery_codes"]


def test_setup_confirm_and_status(user):
    c = api(user)
    assert c.get("/api/v1/auth/2fa").json()["enabled"] is False
    secret = c.post("/api/v1/auth/2fa/setup").json()["secret"]
    assert TwoFactor.objects.get(user=user).secret_encrypted.find(secret) == -1        # stored encrypted
    assert c.post("/api/v1/auth/2fa/confirm", {"code": "000000"}, format="json").status_code == 422
    codes = c.post("/api/v1/auth/2fa/confirm", {"code": now_code(secret)}, format="json").json()["recovery_codes"]
    assert len(codes) == 10 and len(set(codes)) == 10
    assert codes[0] not in str(TwoFactor.objects.get(user=user).recovery_hashes)        # only hashes kept
    assert c.get("/api/v1/auth/2fa").json() | {"confirmed_at": None} == {
        "enabled": True, "recovery_left": 10, "confirmed_at": None}
    assert c.post("/api/v1/auth/2fa/setup").status_code == 422                         # disable first
    assert c.get("/api/v1/auth/me").json()["two_factor"] is True
    assert AuditLog.objects.filter(action="auth.2fa_enabled").exists()


def test_two_step_login_replay_and_recovery(user):
    secret, codes = enable(user)
    anon = api()
    r = anon.post("/api/v1/auth/login", {"username": "sg", "password": "pass-1234"}, format="json").json()
    assert r["two_factor_required"] is True and "token" not in r
    challenge = r["challenge"]
    assert anon.post("/api/v1/auth/login/2fa", {"challenge": "forged", "code": "1"}, format="json").status_code == 422
    assert anon.post("/api/v1/auth/login/2fa", {"challenge": challenge, "code": "000000"},
                     format="json").status_code == 422
    code = now_code(secret, 1)
    ok = anon.post("/api/v1/auth/login/2fa", {"challenge": challenge, "code": code}, format="json")
    assert ok.status_code == 200 and ok.json()["token"]
    again = anon.post("/api/v1/auth/login/2fa", {"challenge": challenge, "code": code}, format="json")
    assert again.status_code == 422                                                    # same code twice: refused
    rec = anon.post("/api/v1/auth/login/2fa", {"challenge": challenge, "code": codes[0].upper()}, format="json")
    assert rec.status_code == 200
    assert anon.post("/api/v1/auth/login/2fa", {"challenge": challenge, "code": codes[0]},
                     format="json").status_code == 422                                 # recovery code: single use
    assert api(user).get("/api/v1/auth/2fa").json()["recovery_left"] == 9


def test_lock_after_five_wrong_codes(user):
    secret, _codes = enable(user)
    anon = api()
    challenge = anon.post("/api/v1/auth/login", {"username": "sg", "password": "pass-1234"},
                          format="json").json()["challenge"]
    for _ in range(5):
        anon.post("/api/v1/auth/login/2fa", {"challenge": challenge, "code": "000000"}, format="json")
    r = anon.post("/api/v1/auth/login/2fa", {"challenge": challenge, "code": now_code(secret, 1)}, format="json")
    assert r.status_code == 429


def test_regenerate_and_disable(user):
    secret, old = enable(user)
    c = api(user)
    new = c.post("/api/v1/auth/2fa/recovery", {"code": now_code(secret, 1)}, format="json").json()["recovery_codes"]
    assert set(new).isdisjoint(old)
    assert c.post("/api/v1/auth/2fa/disable", {"password": "wrong", "code": old[0]}, format="json").status_code == 422
    assert c.post("/api/v1/auth/2fa/disable", {"password": "pass-1234", "code": old[0]},
                  format="json").status_code == 422                                     # old codes no longer valid
    assert c.post("/api/v1/auth/2fa/disable", {"password": "pass-1234", "code": new[0]},
                  format="json").status_code == 204
    assert not TwoFactor.objects.filter(user=user).exists()
    r = api().post("/api/v1/auth/login", {"username": "sg", "password": "pass-1234"}, format="json").json()
    assert r["token"]


def test_organisation_policy_blocks_the_api_until_setup(user):
    from omni.core.models import Grant, Organisation
    from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder
    entity = EntityFactory()
    org = entity.organisation
    clerk = holder(PositionFactory(unit=UnitFactory(entity=entity)), "tasks.view_task")
    admin = holder(PositionFactory(unit=UnitFactory(entity=entity)), "documents.admin")
    root = UserFactory(is_superuser=True)
    assert api(clerk).get("/api/v1/tasks").status_code == 200

    r = api(root).put("/api/v1/auth/security-policy", {"organisation": org.pk, "two_factor_policy": "admins"},
                      format="json")
    assert r.status_code == 200
    assert api(clerk).get("/api/v1/tasks").status_code == 200                          # not an administrator
    blocked = api(admin).get("/api/v1/tasks")
    assert blocked.status_code == 403
    assert api(admin).get("/api/v1/auth/me").json()["two_factor_setup_required"] is True
    from rest_framework.authtoken.models import Token
    plain = APIClient(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=admin).key}")
    assert plain.get(f"/api/v1/entities/{entity.pk}").status_code == 403                # plain Django views too
    secret, _codes = enable(admin)                                                       # setup stays reachable
    assert api(admin).get("/api/v1/tasks").status_code == 200

    api(root).put("/api/v1/auth/security-policy", {"organisation": org.pk, "two_factor_policy": "everyone"},
                  format="json")
    assert api(clerk).get("/api/v1/tasks").status_code == 403
    assert api(clerk).put("/api/v1/auth/security-policy", {"organisation": org.pk, "two_factor_policy": "optional"},
                          format="json").status_code == 403
    assert api(root).put("/api/v1/auth/security-policy", {"organisation": org.pk, "two_factor_policy": "x"},
                         format="json").status_code == 422
    assert Organisation.objects.get(pk=org.pk).two_factor_policy == "everyone"
    assert AuditLog.objects.filter(action="security.two_factor_policy").count() == 2
    assert Grant.objects.exists()
