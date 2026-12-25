"""Portal add-on of module 136: exposure rule, public catalogue, files, reader accounts, online requests."""
import datetime as dt

import pytest
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.test import APIClient

from addons.historical_archives_portal import services as p
from addons.historical_archives_portal.models import FeaturedUnit, PortalAccount, PortalRequest, SearchLog
from addons.historical_archives_portal.workflows import account_flow, request_flow
from modules.historical_archives import services as ha
from modules.historical_archives.models import AccessRule, Creator, DescriptionLevel, DescriptionUnit, ReadingRequest
from modules.historical_archives.workflows import unit_flow
from omni.core.settings import set_setting
from omni.testing import UserFactory
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

TODAY = timezone.localdate()


def setp(w, key, value, e=None):
    set_setting("historical_archives", key, value, actor=UserFactory(is_superuser=True), target_id=(e or w.a).pk)


def unit(w, code, title, level, parent=None, publish=True, **kw):
    kw = {"date_text": "1960", "date_start": dt.date(1960, 1, 1), "date_end": dt.date(1960, 12, 31),
          "extent": "1 boîte", **kw}
    u = DescriptionUnit(entity=w.a, reference_code=code, title=title, parent=parent,
                        level=DescriptionLevel.objects.get(entity=w.a, code=level), creator=w.creator, **kw)
    ha.validate_unit(u)
    u.save()
    if publish:
        unit_flow.run(u, "validate", actor=w.manager)
        unit_flow.run(u, "publish", actor=w.manager)
        u.refresh_from_db()
    return u


@pytest.fixture
def w(db):
    cache.clear()
    w = world("historical_archives", "historical_archives_portal")
    setp(w, "portal.enabled", True)
    setp(w, "description.dates_within_parent", False)
    w.creator = Creator.objects.create(entity=w.a, identifier="C1", name="Mairie de Kribi")
    w.fonds = unit(w, "1K", "Mairie de Kribi", "fonds", access_rule=AccessRule.objects.get(entity=w.a, code="open"))
    w.open = unit(w, "1K1", "Délibérations sur le port", "series", w.fonds, scope_content="Le port de pêche")
    w.closed = unit(w, "1K2", "Personnel", "series", w.fonds, date_end=TODAY,
                    access_rule=AccessRule.objects.get(entity=w.a, code="g50"))
    w.draft = unit(w, "1K3", "Brouillon", "series", w.fonds, publish=False)
    w.web = APIClient()
    w.base = f"/api/v1/portal/{w.a.pk}"
    return w


def active_account(w, email="lectrice@example.org"):
    acc = p.register(w.a.pk, {"email": email, "password": "un-mot-de-passe", "full_name": "Awa Ndiaye",
                               "rules_accepted": True, "category": "researcher"})
    return account_flow.run(acc, "activate", actor=w.manager, data={"id_document": "CNI 123"})


def test_contract_and_defaults(w):
    assert_contract("historical_archives_portal")
    assert_defaults_idempotent("historical_archives_portal", w.a)


def test_rg40_only_published_and_open_units(w):
    ids = {r["id"] for r in p.search(w.a.pk, {})["results"]}
    assert w.open.pk in ids and w.closed.pk not in ids and w.draft.pk not in ids
    assert p.unit_detail(w.a.pk, w.closed.pk) is None
    assert w.web.get(f"{w.base}/units/{w.draft.pk}").status_code == 404


def test_rg40_withdrawn_parent_hides_children(w):
    unit_flow.run(w.fonds, "withdraw", actor=w.manager, data={"reason": "Erreur"})
    assert p.search(w.a.pk, {})["count"] == 0


def test_closed_portal_and_other_entity(w):
    setp(w, "portal.enabled", False)
    assert w.web.get(f"{w.base}/home").status_code == 404
    other = world("historical_archives")
    assert APIClient().get(f"/api/v1/portal/{other.a.pk}/search").status_code == 404


def test_rg41_search_terms_filters_and_log(w):
    r = w.web.get(f"{w.base}/search", {"q": "port"}).json()
    assert [x["reference_code"] for x in r["results"]] == ["1K1"]
    r = w.web.get(f"{w.base}/search", {"fonds": w.fonds.pk, "level": "series"}).json()
    assert r["count"] == 1
    assert SearchLog.objects.filter(entity=w.a, query="port", results=1).exists()
    assert w.web.get(f"{w.base}/search", {"q": "zzz"}).json()["count"] == 0


def test_home_and_unit_detail(w):
    FeaturedUnit.objects.create(entity=w.a, unit=w.open, caption="À découvrir")
    FeaturedUnit.objects.create(entity=w.a, unit=w.closed)
    h = w.web.get(f"{w.base}/home").json()
    assert [f["reference_code"] for f in h["featured"]] == ["1K1"]
    assert [f["reference_code"] for f in h["fonds"]] == ["1K"]
    d = w.web.get(f"{w.base}/units/{w.fonds.pk}").json()
    assert [c["reference_code"] for c in d["children"]] == ["1K1"]
    d = w.web.get(f"{w.base}/units/{w.open.pk}").json()
    assert d["breadcrumb"][0]["reference_code"] == "1K" and d["creator"]["name"] == "Mairie de Kribi"


def test_rg42_files_only_of_visible_units(w):
    ok = ha.add_digital_object(unit=w.open, filename="pv.pdf", content=b"%PDF ok", mime_type="application/pdf",
                               actor=w.manager)
    hidden = ha.add_digital_object(unit=w.closed, filename="rh.pdf", content=b"%PDF rh", mime_type="application/pdf",
                                   actor=w.manager)
    r = w.web.get(f"{w.base}/files/{ok.pk}")
    assert r.status_code == 200 and r.content == b"%PDF ok" and r["Content-Disposition"].startswith("inline")
    assert w.web.get(f"{w.base}/files/{ok.pk}?download=1")["Content-Disposition"].startswith("attachment")
    setp(w, "portal.allow_download", False)
    assert w.web.get(f"{w.base}/files/{ok.pk}?download=1")["Content-Disposition"].startswith("inline")
    assert w.web.get(f"{w.base}/files/{hidden.pk}").status_code == 404


def test_rg43_registration_rules(w):
    base = {"email": "a@b.cm", "password": "court", "full_name": "X", "rules_accepted": True}
    with pytest.raises(ValidationError, match="RG43"):
        p.register(w.a.pk, base)
    with pytest.raises(ValidationError, match="RG43"):
        p.register(w.a.pk, {**base, "password": "assez-long-ok", "rules_accepted": False})
    p.register(w.a.pk, {**base, "password": "assez-long-ok"})
    with pytest.raises(ValidationError, match="RG43"):
        p.register(w.a.pk, {**base, "email": "A@B.cm", "password": "assez-long-ok"})
    acc = PortalAccount.objects.get(entity=w.a, email="a@b.cm")
    assert acc.password_hash != "assez-long-ok" and acc.status == "pending"


def test_rg44_login_token_and_me_api(w):
    w.web.post(f"{w.base}/register", {"email": "x@y.cm", "password": "mot-de-passe-1", "full_name": "Paul Biya",
                                      "rules_accepted": True}, format="json")
    assert w.web.post(f"{w.base}/login", {"email": "x@y.cm", "password": "faux"}, format="json").status_code == 422
    tok = w.web.post(f"{w.base}/login", {"email": "x@y.cm", "password": "mot-de-passe-1"}, format="json").json()
    me = w.web.get(f"{w.base}/me", HTTP_X_PORTAL_TOKEN=tok["token"]).json()
    assert me["status"] == "pending"
    w.web.post(f"{w.base}/logout", HTTP_X_PORTAL_TOKEN=tok["token"])
    assert w.web.get(f"{w.base}/me", HTTP_X_PORTAL_TOKEN=tok["token"]).status_code == 401
    acc = PortalAccount.objects.get(email="x@y.cm")
    account_flow.run(acc, "reject", actor=w.manager, data={"reason": "Identité non vérifiable"})
    with pytest.raises(ValidationError, match="RG44"):
        p.login(w.a.pk, "x@y.cm", "mot-de-passe-1")


def test_rg45_activation_creates_reader_card(w):
    acc = p.register(w.a.pk, {"email": "r@r.cm", "password": "mot-de-passe-1", "full_name": "Rose Mbida",
                               "rules_accepted": True})
    acc = account_flow.run(acc, "validate", actor=w.manager)
    with pytest.raises(ValidationError, match="RG45"):
        account_flow.run(acc, "activate", actor=w.manager)
    acc = account_flow.run(acc, "activate", actor=w.manager, data={"id_document": "CNI 987"})
    assert acc.status == "active" and acc.reader.card_number.startswith("LEC-") and acc.reader.rules_accepted


def test_rg48_rg50_requests_rules(w):
    acc = p.register(w.a.pk, {"email": "n@n.cm", "password": "mot-de-passe-1", "full_name": "N",
                               "rules_accepted": True})
    with pytest.raises(ValidationError, match="RG48"):
        p.submit(acc, {"unit_id": w.open.pk, "wanted_on": str(TODAY)})
    acc = active_account(w)
    with pytest.raises(ValidationError, match="RG49"):
        p.submit(acc, {"unit_id": w.closed.pk, "wanted_on": str(TODAY)})
    with pytest.raises(ValidationError, match="RG50"):
        p.submit(acc, {"unit_id": w.open.pk, "wanted_on": str(TODAY + dt.timedelta(days=400))})
    r = p.submit(acc, {"unit_id": w.open.pk, "wanted_on": str(TODAY + dt.timedelta(days=3))})
    assert r.status == "submitted"


def test_rg51_open_requests_limit_and_cancel(w):
    setp(w, "portal.max_open_requests", 1)
    acc = active_account(w)
    r = p.submit(acc, {"unit_id": w.open.pk, "wanted_on": str(TODAY)})
    with pytest.raises(ValidationError, match="RG51"):
        p.submit(acc, {"unit_id": w.fonds.pk, "wanted_on": str(TODAY)})
    assert p.cancel(acc, r.pk).status == "cancelled"
    with pytest.raises(ValidationError, match="RG52"):
        p.cancel(acc, r.pk)


def test_rg52_accept_creates_communication(w):
    acc = active_account(w)
    r = p.submit(acc, {"unit_id": w.open.pk, "wanted_on": str(TODAY + dt.timedelta(days=2))})
    r = request_flow.run(r, "accept", actor=w.manager)
    q = ReadingRequest.objects.get(pk=r.reading_request_id)
    assert q.status == "approved" and q.reader_id == acc.reader_id and q.number.startswith("COM-")
    assert p.me(acc)["requests"][0]["number"] == q.number


def test_derogation_request_needs_reason_and_reference(w):
    acc = active_account(w)
    with pytest.raises(ValidationError, match="RG49"):
        p.submit(acc, {"kind": "derogation", "unit_id": w.closed.pk, "wanted_on": str(TODAY), "reason": "court"})
    r = p.submit(acc, {"kind": "derogation", "unit_id": w.closed.pk, "wanted_on": str(TODAY),
                       "reason": "Thèse sur l'histoire administrative de Kribi"})
    with pytest.raises(ValidationError, match="RG23"):
        request_flow.run(r, "accept", actor=w.manager)
    r = request_flow.run(r, "accept", actor=w.manager, data={"derogation_ref": "Arrêté 2026/7"})
    assert ReadingRequest.objects.get(pk=r.reading_request_id).derogation


def test_reproduction_request(w):
    acc = active_account(w)
    r = p.submit(acc, {"kind": "reproduction", "unit_id": w.open.pk, "reproduction_type": "scan", "pages": 10})
    r = request_flow.run(r, "accept", actor=w.manager)
    assert r.reproduction.amount == 5000


def test_request_api_and_isolation(w):
    acc = active_account(w)
    tok = p.login(w.a.pk, acc.email, "un-mot-de-passe").token
    r = w.web.post(f"{w.base}/me/requests", {"unit_id": w.open.pk, "wanted_on": str(TODAY)}, format="json",
                   HTTP_X_PORTAL_TOKEN=tok)
    assert r.status_code == 201
    other = world("historical_archives")
    setp(other, "portal.enabled", True, e=other.a)
    assert w.web.get(f"/api/v1/portal/{other.a.pk}/me", HTTP_X_PORTAL_TOKEN=tok).status_code == 401
    assert w.api_nobody.get(f"/api/v1/historical_archives_portal/requests/{PortalRequest.objects.get().pk}") \
        .status_code == 404


def test_rate_limit(w):
    setp(w, "portal.rate_limit", 10)
    codes = [w.web.get(f"{w.base}/home").status_code for _ in range(11)]
    assert codes[:10] == [200] * 10 and codes[10] == 429
