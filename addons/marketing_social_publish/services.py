"""Social publishing.

RG01 — a Facebook or Instagram content of module marketing is scheduled on an active Meta account of the same
       entity (page for Facebook, Instagram id for Instagram); Instagram needs a visual (image link).
RG02 — at its date and time (task every 10 minutes) — or at once with `publish_now` — the post is sent through
       the Meta connector's provider (demo: nothing leaves; meta: Graph API): Facebook /feed (text + link) or
       /photos (visual), Instagram /media then /media_publish.
RG03 — success: the content goes "published" through the marketing workflow (link of the post kept), in the name of
       whoever scheduled it, so the marketing rules (approval first) still apply. Failure: error kept, retried
       until P01 attempts (3), then "failed".
"""
from __future__ import annotations

import datetime as dt
import uuid

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Publication

P = Publication.State
GRAPH = "https://graph.facebook.com/v20.0"


def _max(entity_id) -> int:
    try:
        return int(get_setting("marketing_social_publish", "max_attempts", entity=entity_id) or 3)
    except Exception:  # noqa: BLE001
        return 3


@receiver(pre_save, sender=Publication)
def _check(sender, instance: Publication, **_):
    if instance.pk:
        return
    c, a = instance.content, instance.account
    instance.entity_id = c.entity_id
    if c.channel not in ("facebook", "instagram"):
        raise RuleError("RG01", "Only Facebook and Instagram contents are published here.", "content")
    if a.entity_id != c.entity_id or not a.is_active:
        raise RuleError("RG01", "Choose an active Meta account of the entity.", "account")
    if c.channel == "facebook" and not a.page_id:
        raise RuleError("RG01", "This account has no Facebook page.", "account")
    if c.channel == "instagram" and (not a.instagram_id or not c.asset_url):
        raise RuleError("RG01", "Instagram needs an Instagram account and a visual.", "account")
    if c.status in ("published", "cancelled"):
        raise RuleError("RG01", "This content is already closed.", "content")


def _text(c) -> str:
    return "\n\n".join(x for x in (c.body, c.hashtags) if x).strip()


def post(pub: Publication) -> tuple[str, str]:
    """Returns (post id, public link)."""
    from addons.communication_meta import providers as pv
    acc, c = pub.account, pub.content
    if acc.provider == "demo":
        pid = f"DEMO_{uuid.uuid4().hex[:12]}"
        return pid, f"https://www.facebook.com/{acc.page_id or 'demo'}/posts/{pid}"
    g = pv.Graph()
    token = g._token(acc)
    if c.channel == "facebook":
        if c.asset_url:
            out = g._call("POST", f"{GRAPH}/{acc.page_id}/photos", token, {"url": c.asset_url, "caption": _text(c)})
        else:
            out = g._call("POST", f"{GRAPH}/{acc.page_id}/feed", token, {"message": _text(c)})
        pid = str(out.get("post_id") or out.get("id") or "")
        return pid, f"https://www.facebook.com/{pid}"
    media = g._call("POST", f"{GRAPH}/{acc.instagram_id}/media", token, {"image_url": c.asset_url, "caption": _text(c)})
    out = g._call("POST", f"{GRAPH}/{acc.instagram_id}/media_publish", token, {"creation_id": media.get("id")})
    pid = str(out.get("id", ""))
    link = g._call("GET", f"{GRAPH}/{pid}?fields=permalink", token).get("permalink", "") if pid else ""
    return pid, link


def publish_now(pub: Publication, *, actor=None, **_) -> Publication:
    from modules.marketing.workflows import content_flow
    if pub.state not in (P.SCHEDULED, P.FAILED):
        raise RuleError("RG02", "This publication is closed.")
    pub.attempts += 1
    try:
        pid, link = post(pub)
    except Exception as e:  # noqa: BLE001 — provider or network error
        pub.error = str(e)[:300]
        if pub.attempts >= _max(pub.entity_id):
            pub.state = P.FAILED
            emit("marketing_social_publish.failed", pub, error=pub.error,
                 recipient_ids=[pub.scheduled_by_id], title=f"Publication échouée : {pub.content.title}")
        pub.save()
        return pub
    pub.post_id, pub.error, pub.state = pid, "", P.PUBLISHED
    pub.save()
    content_flow.run(pub.content, "publish", actor=pub.scheduled_by, data={"published_url": link})
    emit("marketing_social_publish.published", pub, url=link)
    return pub


def cancel(pub: Publication, *, actor=None, **_) -> Publication:
    transition(pub, P.CANCELLED, allowed=(P.SCHEDULED, P.FAILED), action="cancel")
    pub.save()
    return pub


def due(now=None) -> int:
    now = timezone.localtime(now or timezone.now())
    n = 0
    for pub in Publication.objects.filter(state=P.SCHEDULED).select_related("content"):
        c = pub.content
        when = dt.datetime.combine(c.publish_on, c.publish_time or dt.time(9, 0), tzinfo=now.tzinfo)
        if when <= now:
            publish_now(pub)
            n += 1
    return n
