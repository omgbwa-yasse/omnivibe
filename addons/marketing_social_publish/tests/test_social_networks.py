"""Several networks per content, the approval checked before anything leaves, and the comments."""
import datetime as dt
import json

import pytest
from django.utils import timezone

from addons.communication_meta import providers as pv
from addons.communication_meta import services as meta
from addons.marketing_social_publish import networks as net
from addons.marketing_social_publish import services as s
from addons.marketing_social_publish.models import Comment, Publication
from modules.crm.models import Lead
from modules.marketing.models import ContentItem
from modules.marketing.workflows import content_flow
from omni.core.settings import set_setting
from omni.sector import RuleError
from omni.testing import UserFactory
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
URL = "/api/v1/marketing_social_publish"
RIGHTS = tuple(f"marketing_social_publish.{r}" for r in ("view", "manage", "operate"))
IMAGE = "https://example.com/a.jpg"


@pytest.fixture
def w():
    out = world("marketing", "communication", "crm", extra=RIGHTS)
    out.acc = meta.save_account(entity_id=out.a.id, data={"kind": "page", "name": "Page", "provider": "demo",
                                                          "page_id": "123", "instagram_id": "456"})
    out.targets = [f"{out.acc.pk}:facebook", f"{out.acc.pk}:instagram"]
    return out


def approval(w, on: bool):
    set_setting("marketing", "approval.content_required", on, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def send(w, path, body, api=None):
    return (api or w.api).post(f"{URL}/{path}", json.dumps({"entity": w.a.pk, **body}), content_type="application/json")


def published(w):
    r = send(w, "compose", {"body": "Promo", "asset_url": IMAGE, "targets": w.targets, "now": True})
    assert r.status_code == 201, r.content
    return [Publication.objects.get(pk=p["id"]) for p in r.json()["publications"]]


def test_one_content_on_two_networks(w):
    approval(w, False)
    fb, ig = published(w)
    assert {fb.network, ig.network} == {"facebook", "instagram"} and fb.state == ig.state == "published"
    assert fb.content_id == ig.content_id and "instagram.com" in ig.url
    assert ContentItem.objects.get(pk=fb.content_id).status == "published"
    board = w.api.get(f"{URL}/board?entity={w.a.pk}").json()
    assert len(board["published"]) == 2 and len(board["targets"]) == 2


def test_compose_refusals(w):
    approval(w, False)
    yesterday = (timezone.localdate() - dt.timedelta(days=1)).isoformat()
    for body in ({"body": "x", "targets": []}, {"body": "", "targets": w.targets},
                 {"body": "x", "targets": w.targets},                                   # Instagram without a visual
                 {"body": "x", "targets": w.targets[:1], "publish_on": yesterday},
                 {"body": "x", "targets": ["999999:facebook"]}, {"body": "x", "targets": "abc"}):
        assert send(w, "compose", body).status_code == 422, body
    assert not ContentItem.objects.exists() and not Publication.objects.exists()        # nothing half written
    assert send(w, "compose", {"body": "x", "targets": w.targets[:1]}, w.api_nobody).status_code == 403
    assert send(w, "compose", {"body": "x", "targets": w.targets[:1]}, w.api_b).status_code == 403


def test_nothing_leaves_before_the_approval(w, monkeypatch):
    approval(w, True)
    r = send(w, "compose", {"body": "Promo", "targets": w.targets[:1], "now": True})
    assert r.status_code == 201 and r.json()["to_approve"] is True
    pub = Publication.objects.get()
    calls = []
    real = net.publish
    monkeypatch.setattr(net, "publish", lambda *a, **k: calls.append(1) or real(*a, **k))
    late = timezone.localtime() + dt.timedelta(days=1)
    assert s.due(late) == 0 and not calls
    with pytest.raises(RuleError):
        s.publish_now(pub, actor=w.manager)
    pub.refresh_from_db()
    assert pub.state == "scheduled" and pub.attempts == 0 and pub.error
    set_setting("marketing", "approval.four_eyes", False, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    content_flow.run(pub.content, "approve", actor=w.manager)
    assert s.due(late) == 1 and s.due(late) == 0 and len(calls) == 1
    pub.refresh_from_db()
    assert pub.state == "published" and pub.error == ""


def test_one_network_fails_the_other_goes_out(w, monkeypatch):
    approval(w, False)
    set_setting("marketing_social_publish", "max_attempts", 1, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    real = net.publish

    def flaky(acc, network, **k):
        if network == "instagram":
            raise pv.ProviderError("Image refusée")
        return real(acc, network, **k)

    monkeypatch.setattr(net, "publish", flaky)
    fb, ig = published(w)
    assert (fb.state, ig.state, ig.error) == ("published", "failed", "Image refusée")
    assert ContentItem.objects.get(pk=fb.content_id).status == "published"
    monkeypatch.setattr(net, "publish", real)
    assert s.publish_now(ig, actor=w.manager).state == "published"                      # retried by hand


def test_cancelled_content_is_never_sent(w):
    approval(w, False)
    send(w, "compose", {"body": "Promo", "targets": w.targets[:1]})
    pub = Publication.objects.get()
    ContentItem.objects.filter(pk=pub.content_id).update(status="cancelled")
    s.due(timezone.localtime() + dt.timedelta(days=1))
    pub.refresh_from_db()
    assert pub.state == "cancelled" and not pub.post_id


def hook(w, obj, change):
    raw = json.dumps({"object": obj, "entry": [{"id": "123", "changes": [change]}]}).encode()
    return w.api_nobody.post(f"/api/v1/communication_meta/webhook/{w.acc.key}", raw, content_type="application/json",
                             HTTP_X_HUB_SIGNATURE_256=meta.signature(w.acc, raw))


def fb_change(pub, ref, text="Prix ?", verb="add", who="77", parent=None):
    return {"field": "feed", "value": {"item": "comment", "verb": verb, "comment_id": ref, "post_id": pub.post_id,
                                       "parent_id": parent or pub.post_id, "message": text, "created_time": 1798600000,
                                       "from": {"id": who, "name": "Awa"}}}


def test_webhook_thread(w):
    approval(w, False)
    fb, ig = published(w)
    assert hook(w, "page", fb_change(fb, "c1")).json()["changes"] == 1
    hook(w, "page", fb_change(fb, "c1"))                                                # sent twice by Meta
    c = Comment.objects.get()
    assert (c.publication, c.state, c.author_name, c.parent) == (fb, "new", "Awa", None)
    hook(w, "page", fb_change(fb, "c2", "15 000 F", who="123", parent="c1"))            # answered on Facebook itself
    c.refresh_from_db()
    assert c.state == "answered" and c.replies.get().ours
    hook(w, "page", fb_change(fb, "c3", "Merci, et la livraison ?", parent="c2"))       # reopened, same thread
    c.refresh_from_db()
    assert c.state == "new" and c.replies.count() == 2
    hook(w, "page", fb_change(fb, "c1", "Prix du bleu ?", verb="edited"))
    c.refresh_from_db()
    assert c.text == "Prix du bleu ?" and c.state == "new"
    hook(w, "page", fb_change(fb, "c1", verb="remove"))
    assert not Comment.objects.exists()
    hook(w, "instagram", {"field": "comments", "value": {"id": "i1", "text": "Top", "media": {"id": ig.post_id},
                                                         "from": {"id": "9", "username": "laure"}}})
    assert Comment.objects.get().publication == ig
    assert hook(w, "page", {"field": "feed", "value": {"item": "like", "verb": "add"}}).json()["ignored"] == 1


def test_answer_hide_assign_and_lead(w, monkeypatch):
    approval(w, False)
    fb, _ig = published(w)
    c = s.simulate_comment(fb, name="Samuel", text="Intéressé, appelez le 677 45 12 90")
    box = w.api.get(f"{URL}/inbox?entity={w.a.pk}&c={c.pk}").json()
    assert box["counts"]["new"] == 1 and box["thread"]["reach"] == "677 45 12 90" and box["can_lead"]
    agents = {a["id"] for a in box["agents"]}
    assert w.manager.pk in agents and w.nobody.pk not in agents and w.outsider.pk not in agents

    monkeypatch.setattr(net, "reply", lambda *a: (_ for _ in ()).throw(pv.ProviderError("Refus")))
    assert send(w, f"comments/{c.pk}/reply", {"text": "Bonjour"}).status_code == 422
    assert Comment.objects.count() == 1                                                 # nothing kept: it did not leave
    monkeypatch.setattr(net, "reply", lambda *a: "r1")
    assert send(w, f"comments/{c.pk}/reply", {"text": " "}).status_code == 422
    assert send(w, f"comments/{c.pk}/reply", {"text": "Bonjour Samuel"}).status_code == 200
    c.refresh_from_db()
    assert c.state == "answered" and c.assignee == w.manager and c.replies.get().text == "Bonjour Samuel"

    assert send(w, f"comments/{c.pk}/hide", {}).status_code == 200
    c.refresh_from_db()
    assert c.hidden
    assert send(w, f"comments/{c.pk}/assign", {"user_id": w.nobody.pk}).status_code == 422
    assert send(w, f"comments/{c.pk}/assign", {"user_id": 0}).status_code == 200

    assert send(w, f"comments/{c.pk}/create_lead", {}).status_code == 200
    lead = Lead.objects.get()
    assert lead.phone.replace(" ", "").endswith("677451290") and lead.contact_name == "Samuel"
    assert send(w, f"comments/{c.pk}/create_lead", {}).status_code == 422               # once
    other = s.simulate_comment(fb, text="Super")
    assert send(w, f"comments/{other.pk}/create_lead", {}).status_code == 422           # no way to reach them


def test_isolation_and_no_typed_comment(w):
    approval(w, False)
    c = s.simulate_comment(published(w)[0], text="Privé")
    for path in (f"board?entity={w.a.pk}", f"inbox?entity={w.a.pk}"):
        assert w.api_b.get(f"{URL}/{path}").status_code == 403
        assert w.api_nobody.get(f"{URL}/{path}").status_code == 403
    assert w.api_b.get(f"{URL}/inbox?entity={w.b.pk}&c={c.pk}").json()["thread"] is None
    assert send(w, f"comments/{c.pk}/reply", {"text": "x"}, w.api_b).status_code == 404
    assert send(w, "comments", {"entity_id": w.a.pk, "text": "faux"}).status_code in (400, 405, 422)
    assert Comment.objects.count() == 1


def test_graph_calls(w, monkeypatch):
    """The addresses and bodies sent to Meta, and the reading of its comments."""
    approval(w, False)
    calls = []

    def fake(self, method, url, token, body=None, raw=False):
        calls.append((method, url.removeprefix(pv.GRAPH + "/"), body))
        if "/comments?" in url:
            return {"data": [{"id": "k2", "message": "Oui", "from": {"id": "123", "name": "Page"},
                              "parent": {"id": "k1"}, "created_time": "2026-12-29T10:05:00+0000"},
                             {"id": "k1", "message": "Ouvert ?", "from": {"id": "8", "name": "Paul"},
                              "created_time": "2026-12-29T10:00:00+0000"}]}
        return {"id": "123_9", "post_id": "123_9"}

    monkeypatch.setattr(pv.Graph, "_call", fake)
    w.acc.provider = "meta"
    w.acc.set_secrets(access_token="t")
    w.acc.save()
    r = send(w, "compose", {"body": "Bonjour", "targets": w.targets[:1], "now": True})
    assert r.json()["publications"][0]["state"] == "published", r.content
    assert calls[0] == ("POST", "123/feed", {"message": "Bonjour"})
    assert send(w, "refresh", {}).json() == {"new": 2, "errors": []}
    assert send(w, "refresh", {}).json()["new"] == 0
    top = Comment.objects.get(external_id="k1")
    assert top.state == "answered" and top.replies.get().ours and top.posted_at.year == 2026
    s.reply(top, actor=w.manager, text="À 8 h")
    assert calls[-1] == ("POST", "k1/comments", {"message": "À 8 h"})
    s.hide(top)
    assert calls[-1] == ("POST", "k1", {"is_hidden": True})


def test_demo_seed(w):
    from addons.marketing_social_publish.demo import seed

    assert seed(w.a, UserFactory(is_superuser=True)) and not seed(w.a, w.manager)
    assert Comment.objects.filter(parent=None, state="new").count() == 2
