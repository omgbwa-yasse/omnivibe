"""One-click connection (Meta, LinkedIn), LinkedIn posts and comments, webhook of the application. No network."""
import datetime as dt
import hashlib
import hmac
import json
import time
import urllib.parse

import pytest
import responses
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from addons.communication_meta import providers as pv
from addons.communication_meta import services as meta
from addons.communication_meta.models import MetaAccount
from addons.marketing_social_publish import connect, linkedin
from addons.marketing_social_publish import services as s
from addons.marketing_social_publish.models import Comment, Publication, SocialAccount
from omni.core.settings import set_setting
from omni.sector import RuleError
from omni.testing import UserFactory
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
URL = "/api/v1/marketing_social_publish"
RIGHTS = tuple(f"marketing_social_publish.{r}" for r in ("view", "manage", "operate"))
POST = "urn:li:share:1"
TOP = "urn:li:comment:(urn:li:activity:9,11)"


@pytest.fixture
def w(monkeypatch):
    for name in ("OMNI_META_APP_ID", "OMNI_LINKEDIN_CLIENT_ID"):
        monkeypatch.setenv(name, "app")
    for name in ("OMNI_META_APP_SECRET", "OMNI_LINKEDIN_CLIENT_SECRET", "OMNI_META_VERIFY_TOKEN"):
        monkeypatch.setenv(name, "s3cret")
    out = world("marketing", "communication", "crm", extra=RIGHTS)
    set_setting("marketing", "approval.content_required", False, actor=UserFactory(is_superuser=True),
                target_id=out.a.pk)
    return out


def send(w, path, body, api=None):
    return (api or w.api).post(f"{URL}/{path}", json.dumps({"entity": w.a.pk, **body}), content_type="application/json")


def state_of(w, provider):
    r = send(w, "accounts/start", {"provider": provider})
    assert r.status_code == 200, r.content
    return urllib.parse.parse_qs(urllib.parse.urlsplit(r.json()["url"]).query)["state"][0]


def meta_login(monkeypatch, pages=None):
    """Answers of Meta to the login; returns the calls."""
    calls = []
    pages = pages if pages is not None else [
        {"id": "123", "name": "Page A", "access_token": "PAGE-A", "instagram_business_account": {"id": "456"}},
        {"id": "124", "name": "Page B", "access_token": "PAGE-B"}]

    def fake(self, method, url, token, body=None, raw=False):
        calls.append((method, url.removeprefix(pv.GRAPH), token))
        if "/oauth/access_token" in url:
            return {"access_token": "LONG" if "fb_exchange_token" in url else "SHORT"}
        return {"data": pages} if "/me/accounts" in url else {"success": True}

    monkeypatch.setattr(pv.Graph, "_call", fake)
    return calls


def linkedin_page(w, **kw):
    acc = SocialAccount(entity=w.a, network="linkedin", provider="linkedin", name="Omni SA", external_id="77",
                        expires_at=timezone.now() + dt.timedelta(days=50), created_by=w.manager, **kw)
    acc.set_tokens({"access_token": "LI-TOKEN"})
    acc.save()
    return acc


def test_meta_pages_in_one_click(w, monkeypatch):
    calls = meta_login(monkeypatch)
    r = send(w, "accounts/finish", {"code": "C", "state": state_of(w, "meta")})
    assert r.status_code == 200 and r.json() == {"entity": w.a.pk, "names": ["Page A", "Page B"]}, r.content
    a, b = MetaAccount.objects.order_by("page_id")
    assert a.via_app and a.instagram_id == "456" and a.secret("access_token") == "PAGE-A" and a.verified_at
    assert a.channel_id != b.channel_id and a.instagram_channel and not b.instagram_channel
    assert ("fb_exchange_token=SHORT" in calls[1][1]) and calls[2][2] == "LONG"
    assert sum("/subscribed_apps" in c[1] for c in calls) == 2
    send(w, "accounts/finish", {"code": "C", "state": state_of(w, "meta")})              # reconnected: no double
    assert MetaAccount.objects.count() == 2
    board = w.api.get(f"{URL}/board?entity={w.a.pk}").json()
    assert {t["network"] for t in board["targets"]} == {"facebook", "instagram"}

    # What the login proved cannot be typed over: the shared webhook would give the events of another page.
    meta.save_account(entity_id=w.a.pk, data={"name": "Nom", "page_id": "999", "access_token": "X"}, account=a)
    a.refresh_from_db()
    assert (a.name, a.page_id, a.secret("access_token")) == ("Nom", "123", "PAGE-A")

    channel = a.channel_id
    assert send(w, "accounts/disconnect", {"ref": str(a.pk)}).status_code == 200
    a.refresh_from_db()
    assert not a.is_active and not a.has_secret("access_token") and calls[-1][0] == "DELETE"
    with pytest.raises(ValidationError):
        meta.save_account(entity_id=w.a.pk, data={"is_active": True}, account=a)
    a.refresh_from_db()
    assert not a.is_active
    send(w, "accounts/finish", {"code": "C", "state": state_of(w, "meta")})
    a.refresh_from_db()
    assert a.is_active and a.channel_id == channel                                      # its conversations follow


def test_state_belongs_to_one_person_and_one_moment(w, monkeypatch):
    meta_login(monkeypatch)
    state = state_of(w, "meta")
    other = UserFactory(is_superuser=True)
    with pytest.raises(RuleError):
        connect.finish(actor=other, code="C", state=state)
    assert send(w, "accounts/finish", {"code": "C", "state": state + "x"}).status_code == 422
    assert send(w, "accounts/finish", {"code": "", "state": state}).status_code == 422
    now = time.time()
    monkeypatch.setattr(connect.signing.time, "time", lambda: now + 700)
    assert send(w, "accounts/finish", {"code": "C", "state": state}).status_code == 422
    assert not MetaAccount.objects.exists()


def test_rights_missing_keys_and_no_page(w, monkeypatch):
    for api in (w.api_nobody, w.api_b):
        for path in ("start", "demo", "disconnect"):
            assert send(w, f"accounts/{path}", {"provider": "linkedin"}, api).status_code == 403
        assert api.get(f"{URL}/accounts?entity={w.a.pk}").status_code == 403
    assert send(w, "accounts/start", {"provider": "tiktok"}).status_code == 422
    meta_login(monkeypatch, pages=[])
    r = send(w, "accounts/finish", {"code": "C", "state": state_of(w, "meta")})
    assert r.status_code == 422 and "page" in r.content.decode()
    monkeypatch.delenv("OMNI_LINKEDIN_CLIENT_ID")
    assert send(w, "accounts/start", {"provider": "linkedin"}).status_code == 422
    ready = {p["key"]: p["ready"] for p in w.api.get(f"{URL}/accounts?entity={w.a.pk}").json()["providers"]}
    assert ready == {"meta": True, "linkedin": False}


def app_hook(entry_id, change, secret="s3cret"):
    raw = json.dumps({"object": "page", "entry": [{"id": entry_id, "changes": [change]}]}).encode()
    sig = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return Client().post("/api/v1/communication_meta/webhook", raw, content_type="application/json",
                         HTTP_X_HUB_SIGNATURE_256=sig)


def test_webhook_of_the_application(w, monkeypatch):
    url = "/api/v1/communication_meta/webhook"
    ask = {"hub.mode": "subscribe", "hub.challenge": "42"}
    assert Client().get(url, {**ask, "hub.verify_token": "s3cret"}).content == b"42"
    assert Client().get(url, {**ask, "hub.verify_token": "é"}).status_code == 403
    meta_login(monkeypatch)
    connect.finish(actor=w.manager, code="C", state=state_of(w, "meta"))
    # The entity B typed the number of a page it does not own: it must never receive its events.
    meta.save_account(entity_id=w.b.pk, data={"kind": "page", "name": "Intrus", "provider": "meta", "page_id": "123",
                                              "access_token": "x", "app_secret": "y"})
    change = {"field": "feed", "value": {"item": "comment", "verb": "add", "comment_id": "c1", "post_id": "123_1",
                                         "parent_id": "123_1", "message": "Prix ?", "from": {"id": "7", "name": "Awa"}}}
    assert app_hook("123", change, secret="faux").status_code == 403
    assert app_hook("123", change).status_code == 200
    assert Comment.objects.get().entity_id == w.a.pk
    assert app_hook("999", change).status_code == 200 and Comment.objects.count() == 1
    monkeypatch.delenv("OMNI_META_APP_SECRET")
    assert app_hook("123", change, secret="").status_code == 403                        # not set up: nothing accepted


@responses.activate
def test_linkedin_login(w):
    responses.post(f"{linkedin.OAUTH}/accessToken", json={"access_token": "LI-TOKEN", "expires_in": 5184000})
    responses.get(f"{linkedin.API}/organizationAcls", json={"elements": [{"organization": "urn:li:organization:77"}]})
    responses.get(f"{linkedin.API}/organizations/77", json={"localizedName": "Omni SA"})
    r = send(w, "accounts/finish", {"code": "C", "state": state_of(w, "linkedin")})
    assert r.json().get("names") == ["Omni SA"], r.content
    acc = SocialAccount.objects.get()
    assert "LI-TOKEN" not in acc.secrets_enc and not acc.renewable and (acc.expires_at - timezone.now()).days >= 58
    seen = w.api.get(f"{URL}/social-accounts?entity={w.a.pk}")
    assert seen.status_code == 200 and "Omni SA" in seen.content.decode() and "secrets_enc" not in seen.content.decode()
    assert "secrets_enc" not in w.api.get(f"{URL}/_schema").content.decode()
    # Told once, a week before the end.
    assert connect.warn_expiring() == 0
    SocialAccount.objects.update(expires_at=timezone.now() + dt.timedelta(days=3))
    assert connect.warn_expiring() == 1 and connect.warn_expiring() == 0


@responses.activate
def test_linkedin_post_with_an_image(w, monkeypatch):
    acc = linkedin_page(w)
    monkeypatch.setattr("modules.api.webhooks.download", lambda url, size: b"\x89PNG....")
    up = "https://www.linkedin.com/dms-uploads/x"
    responses.post(f"{linkedin.API}/images", json={"value": {"uploadUrl": up, "image": "urn:li:image:5"}})
    responses.put(up, status=201)
    responses.get(f"{linkedin.API}/images/urn%3Ali%3Aimage%3A5", json={"status": "AVAILABLE"})
    responses.post(f"{linkedin.API}/posts", status=201, headers={"x-restli-id": POST})
    r = send(w, "compose", {"body": "Promo (-20 %) * #Douala", "asset_url": "https://example.com/a.png", "now": True,
                            "targets": [f"s{acc.pk}:linkedin"]})
    assert r.status_code == 201 and r.json()["publications"][0]["state"] == "published", r.content
    pub = Publication.objects.get()
    assert (pub.post_id, pub.url) == (POST, f"https://www.linkedin.com/feed/update/{POST}")
    call = responses.calls[-1].request
    body = json.loads(call.body)
    assert body["commentary"] == r"Promo \(-20 %\) \* #Douala" and body["author"] == "urn:li:organization:77"
    assert body["content"]["media"]["id"] == "urn:li:image:5" and call.headers["Linkedin-Version"] == linkedin.VERSION


@responses.activate
def test_linkedin_comments(w):
    acc = linkedin_page(w)
    responses.post(f"{linkedin.API}/posts", status=201, headers={"x-restli-id": POST})
    send(w, "compose", {"body": "Bonjour", "now": True, "targets": [f"s{acc.pk}:linkedin"]})

    def row(ref, text, actor, **kw):
        return {"commentUrn": ref, "message": {"text": text}, "actor": actor, "created": {"time": 1798600000000}, **kw}

    q = urllib.parse.quote
    mine = "urn:li:comment:(urn:li:activity:9,12)"
    responses.get(f"{linkedin.API}/socialActions/{q(POST, safe='')}/comments", json={"elements": [
        row(TOP, "Vos tarifs ? 677 45 12 90", "urn:li:person:Z")]})
    replies = f"{linkedin.API}/socialActions/{q(TOP, safe='')}/comments"
    responses.get(replies, json={"elements": []})
    assert send(w, "refresh", {}).json() == {"new": 1, "errors": []}
    assert send(w, "refresh", {}).json()["new"] == 0
    c = Comment.objects.get()
    assert c.state == "new" and c.social_account == acc and c.account is None and c.posted_at.year == 2026
    responses.post(replies, status=201, json={"commentUrn": mine})
    assert send(w, f"comments/{c.pk}/reply", {"text": "Bonjour, voici"}).status_code == 200
    sent = json.loads(responses.calls[-1].request.body)
    assert sent == {"actor": "urn:li:organization:77", "object": POST, "message": {"text": "Bonjour, voici"},
                    "parentComment": TOP}
    # Read again, our answer is recognised and the thread stays answered.
    responses.replace(responses.GET, replies, json={"elements": [row(mine, "Bonjour, voici",
                                                                     "urn:li:organization:77")]})
    assert send(w, "refresh", {}).json()["new"] == 0
    c.refresh_from_db()
    assert c.state == "answered" and c.replies.get().ours
    assert send(w, f"comments/{c.pk}/hide", {}).status_code == 422
    assert w.api.get(f"{URL}/inbox?entity={w.a.pk}&c={c.pk}").json()["thread"]["account"] == "Omni SA"


@responses.activate
def test_linkedin_token_renewed_or_lost(w):
    acc = linkedin_page(w)
    SocialAccount.objects.filter(pk=acc.pk).update(expires_at=timezone.now() - dt.timedelta(days=1))
    r = send(w, "compose", {"body": "Bonjour", "now": True, "targets": [f"s{acc.pk}:linkedin"]})
    assert "reconnectez" in r.json()["publications"][0]["error"]
    acc.refresh_from_db()
    acc.set_tokens({"access_token": "OLD", "refresh_token": "R"})
    acc.save()
    responses.post(f"{linkedin.OAUTH}/accessToken", json={"access_token": "NEW", "expires_in": 5184000})
    responses.post(f"{linkedin.API}/posts", status=201, headers={"x-restli-id": POST})
    assert s.publish_now(Publication.objects.get(), actor=w.manager).state == "published"
    acc.refresh_from_db()
    assert acc.tokens() == {"access_token": "NEW", "refresh_token": "R"} and acc.expires_at > timezone.now()


def test_demo_page_then_disconnected(w):
    assert send(w, "accounts/demo", {}).status_code == 200 and send(w, "accounts/demo", {}).status_code == 200
    acc = SocialAccount.objects.get()
    out = {"body": "Bonjour", "targets": [f"s{acc.pk}:linkedin"]}
    assert send(w, "compose", {**out, "now": True}).json()["publications"][0]["state"] == "published"
    c = s.simulate_comment(Publication.objects.get(), text="Top")
    assert c.network == "linkedin" and s.reply(c, actor=w.manager, text="Merci").ours
    later = (timezone.localdate() + dt.timedelta(days=1)).isoformat()
    send(w, "compose", {**out, "publish_on": later})
    assert send(w, "accounts/disconnect", {"ref": f"s{acc.pk}"}).status_code == 200
    assert s.due(timezone.localtime() + dt.timedelta(days=3)) == 0
    waiting = Publication.objects.get(state="scheduled")
    assert waiting.attempts == 0 and "reconnectez" in waiting.error
    assert send(w, "compose", {**out, "now": True}).status_code == 422
    c.refresh_from_db()
    with pytest.raises(RuleError):
        s.reply(c, actor=w.manager, text="Encore")


def test_image_address_must_be_public(settings):
    from modules.api.webhooks import download

    for url in ("https://127.0.0.1/a.png", "https://169.254.169.254/latest", "http://example.com/a.png"):
        with pytest.raises((ValueError, ValidationError)):
            download(url, 1000)
