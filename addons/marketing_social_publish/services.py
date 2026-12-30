"""Social networks (add-on of module marketing).

RG01 — a content is scheduled on an active account of the same entity (Meta page for Facebook, Instagram id for
       Instagram, company page for LinkedIn), once per account and network; Instagram needs a public image link.
RG02 — at its date and time (task every 10 minutes) — or at once with `publish_now` — the post is sent. The marketing
       rules are checked before anything leaves: approval, and the right to publish of whoever scheduled it. A content
       waiting for its approval waits here too; a cancelled content cancels its publications.
RG03 — the content becomes "published" once none of its publications is still waiting and one of them is out (first
       link kept). Failure: error kept, retried until P01 attempts (3), then "failed" and the author is warned.
RG04 — comments come from the webhook of Meta, or from the reading of the recent posts (task every 15 minutes, P02
       days). The same comment is recorded once; ours close the thread, a new one from the public reopens it.
RG05 — an answer is recorded only once the network has accepted it. Hiding a comment hides it on the network too
       (LinkedIn has no such thing: refused).
RG06 — a thread is given to somebody who may operate the add-on in this entity.
RG07 — a comment becomes a lead of the CRM once, with a phone number or an e-mail (found in its text, or typed).
RG08, RG09 — connection of the accounts: connect.py.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
import uuid

from django.db import transaction
from django.db.models import Q
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm, has_perm
from omni.core.settings import get_setting
from omni.sector import RuleError as SectorRuleError
from omni.sector import emit, transition

from . import networks as net
from .i18n import message
from .models import NETWORKS, Comment, Publication, SocialAccount, through

M = "marketing_social_publish"
P = Publication.State
C = Comment.State
LABEL = {"facebook": "Facebook", "instagram": "Instagram", "linkedin": "LinkedIn"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"\+?\d(?:[ .-]?\d){7,14}")
log = logging.getLogger(__name__)


class RuleError(SectorRuleError):
    """Refusal of a rule, in the language of whoever reads it."""

    def __init__(self, rule: str, text: str, field: str = "__all__"):
        super().__init__(rule, message(text), field)


def _int(key: str, entity_id: int, default: int) -> int:
    try:
        return int(get_setting(M, key, entity=entity_id) or default)
    except Exception:  # noqa: BLE001
        return default


# ── Publications ──────────────────────────────────────────────────────────────────────────────


def ref(account) -> str:
    """Name of an account in the screens: its number, after « s » outside Meta."""
    return f"s{account.pk}" if isinstance(account, SocialAccount) else str(account.pk)


def find_account(entity_id: int, value: str):
    from addons.communication_meta.models import MetaAccount

    number = value.removeprefix("s")
    if not number.isdecimal():
        return None
    model = SocialAccount if value.startswith("s") else MetaAccount
    return model.objects.filter(pk=int(number), entity_id=entity_id, is_active=True).first()


def networks_of(account) -> list[str]:
    if isinstance(account, SocialAccount):
        return [account.network] if account.is_active else []
    if account.kind != "page" or not account.is_active:
        return []
    return [n for n, ref in (("facebook", account.page_id), ("instagram", account.instagram_id)) if ref]


@receiver(pre_save, sender=Publication)
def _check(sender, instance: Publication, **_):
    if instance.pk:
        return
    c, a = instance.content, instance.via
    instance.entity_id = c.entity_id
    instance.network = instance.network or c.channel
    if instance.network not in dict(NETWORKS):
        raise RuleError("RG01", "Only Facebook, Instagram and LinkedIn are connected.", "network")
    if a is None or a.entity_id != c.entity_id or not a.is_active:
        raise RuleError("RG01", "Choose an active account of the entity.", "account")
    if (instance.network == "linkedin") != isinstance(a, SocialAccount):
        raise RuleError("RG01", "This account does not publish on this network.", "account")
    if instance.network == "facebook" and not a.page_id:
        raise RuleError("RG01", "This account has no Facebook page.", "account")
    if instance.network == "instagram" and (not a.instagram_id or not c.asset_url):
        raise RuleError("RG01", "Instagram needs an Instagram account and a visual.", "account")
    if c.status in ("published", "cancelled"):
        raise RuleError("RG01", "This content is already closed.", "content")
    same = Publication.objects.filter(content=c, network=instance.network, **through(a))
    if same.exclude(state=P.CANCELLED).exists():
        raise RuleError("RG01", "This content is already scheduled on this network.", "network")


def _text(c) -> str:
    return "\n\n".join(x for x in (c.body, c.hashtags) if x).strip()


def _siblings(pub: Publication):
    return Publication.objects.filter(content_id=pub.content_id)


def blocked(pub: Publication) -> str:
    """RG02 — Why the content may not leave now ('' when it may). Asked before anything is sent."""
    from modules.marketing.workflows import content_flow

    c = pub.content
    if not pub.via.is_active:
        return "This account is disconnected: connect it again."
    if c.status == "published":                         # another network of the same content is already out
        return "" if _siblings(pub).filter(state=P.PUBLISHED).exists() else "This content is already closed."
    if c.status not in content_flow.transitions["publish"].sources or (
            c.status != "approved" and get_setting("marketing", "approval.content_required", entity=c.entity_id)):
        return "This content must be approved first."
    if not has_perm(pub.scheduled_by, "marketing.publish_contentitem", entity_id=c.entity_id):
        return "Whoever scheduled this content may not publish it."
    return ""


def _close_content(pub: Publication) -> None:
    """RG03 — The content follows its publications."""
    from modules.marketing.models import ContentItem
    from modules.marketing.workflows import content_flow

    if _siblings(pub).filter(state=P.SCHEDULED).exists():
        return
    out = _siblings(pub).filter(state=P.PUBLISHED).order_by("published_at", "id").first()
    content = ContentItem.objects.get(pk=pub.content_id)
    if out is None or content.status in ContentItem.FINAL:
        return
    try:
        with transaction.atomic():
            content_flow.run(content, "publish", actor=out.scheduled_by, data={"published_url": out.url})
    except Exception:  # noqa: BLE001 — the post is out: its record must stay, whatever the content says
        log.exception("Content %s could not be closed after its publication", content.pk)


@transaction.atomic
def publish_now(pub: Publication, *, actor=None, **_) -> Publication:
    pub = Publication.objects.select_for_update().get(pk=pub.pk)    # two tasks never send the same post
    if pub.state not in (P.SCHEDULED, P.FAILED):
        raise RuleError("RG02", "This publication is closed.")
    if pub.content.status == "cancelled":
        raise RuleError("RG02", "This content is cancelled.")
    if why := blocked(pub):
        raise RuleError("RG02", why)
    pub.attempts += 1
    try:
        pid, link = net.publish(pub.via, pub.network, text=_text(pub.content), image=pub.content.asset_url)
    except Exception as e:  # noqa: BLE001 — provider or network error
        pub.error = str(e)[:300]
        if pub.attempts >= _int("max_attempts", pub.entity_id, 3):
            pub.state = P.FAILED
            emit("marketing_social_publish.failed", pub, error=pub.error, recipient_ids=[pub.scheduled_by_id],
                 title=f"Publication échouée : {pub.content.title}")
        pub.save()
        _close_content(pub)
        return pub
    pub.post_id, pub.url, pub.error, pub.state, pub.published_at = pid, link, "", P.PUBLISHED, timezone.now()
    pub.save()
    _close_content(pub)
    emit("marketing_social_publish.published", pub, url=link)
    return pub


def cancel(pub: Publication, *, actor=None, **_) -> Publication:
    transition(pub, P.CANCELLED, allowed=(P.SCHEDULED, P.FAILED), action="cancel")
    pub.save()
    _close_content(pub)
    return pub


def due(now=None) -> int:
    now = timezone.localtime(now or timezone.now())
    n = 0
    waiting = Publication.objects.filter(state=P.SCHEDULED, content__publish_on__lte=now.date())
    for pub in waiting.select_related("content", "account", "social_account", "scheduled_by").order_by("id"):
        c = pub.content
        when = dt.datetime.combine(c.publish_on, c.publish_time or dt.time(9, 0), tzinfo=now.tzinfo)
        if when > now or not is_enabled(M, pub.entity_id):
            continue
        if c.status == "cancelled":
            cancel(pub)
        elif why := blocked(pub):                                   # kept waiting: no attempt is spent
            Publication.objects.filter(pk=pub.pk).update(error=message(why))
        else:
            try:
                publish_now(pub)
                n += 1
            except Exception:  # noqa: BLE001 — one publication never stops the others
                log.exception("Publication %s", pub.pk)
    return n


@transaction.atomic
def compose(*, entity_id: int, actor, data: dict) -> tuple[object, list[Publication], bool]:
    """One content, written once, scheduled on every chosen network. Returns (content, publications, to approve)."""
    from modules.marketing import services as mk
    from modules.marketing.models import ContentItem
    from modules.marketing.workflows import content_flow

    ensure_perm(actor, "marketing.add_contentitem", entity_id=entity_id)
    ensure_perm(actor, f"{M}.operate", entity_id=entity_id)
    raw_targets = data.get("targets")
    targets = list(dict.fromkeys(str(t) for t in raw_targets)) if isinstance(raw_targets, list) else []
    if not targets:
        raise RuleError("RG01", "Choose at least one network.", "targets")
    body, title = str(data.get("body") or "").strip(), str(data.get("title") or "").strip()
    image = str(data.get("asset_url") or "").strip()
    if not body and not image:
        raise RuleError("RG01", "Write the text or add a visual.", "body")
    now = timezone.localtime()
    try:
        on = dt.date.fromisoformat(str(data["publish_on"])) if data.get("publish_on") else now.date()
        at = dt.time.fromisoformat(str(data["publish_time"])) if data.get("publish_time") else now.time()
    except ValueError:
        raise RuleError("RG01", "Invalid date or time.", "publish_on") from None
    if dt.datetime.combine(on, at, tzinfo=now.tzinfo) < now - dt.timedelta(minutes=5):
        raise RuleError("RG01", "This date is already past.", "publish_on")
    chosen = []
    for t in targets:
        pk, _sep, network = t.partition(":")
        acc = find_account(entity_id, pk)
        if acc is None or network not in networks_of(acc):
            raise RuleError("RG01", "Choose an active account of the entity.", "targets")
        chosen.append((acc, network))
    item = ContentItem(entity_id=entity_id, title=(title or body or "Publication").splitlines()[0][:200],
                       channel=chosen[0][1], publish_on=on, publish_time=at.replace(second=0, microsecond=0), body=body,
                       asset_url=image, hashtags=str(data.get("hashtags") or "").strip(), author=actor,
                       created_by=actor)
    mk.validate_content(item)
    item.full_clean(exclude=["entity", "author", "created_by"])
    item.save()
    pubs = [Publication.objects.create(content=item, network=network, scheduled_by=actor, created_by=actor,
                                       **through(acc)) for acc, network in chosen]
    to_approve = bool(get_setting("marketing", "approval.content_required", entity=entity_id))
    if to_approve:
        item = content_flow.run(item, "submit", actor=actor)
    return item, pubs, to_approve


# ── Comments ──────────────────────────────────────────────────────────────────────────────────


@receiver(pre_save, sender=Comment)
def _from_network(sender, instance: Comment, **_):
    if instance.via is None or not instance.external_id:
        raise RuleError("RG04", "Comments come from the networks.")


def root(c: Comment) -> Comment:
    return c.parent if c.parent_id else c


def _thread(c: Comment):
    top = root(c)
    return Comment.objects.filter(Q(pk=top.pk) | Q(parent=top))


def _set_state(c: Comment, state: str) -> None:
    _thread(c).update(state=state, updated_at=timezone.now())
    c.state = state


def own_refs(acc) -> tuple:
    """How the network names us when we write ourselves."""
    return (net.linkedin.urn(acc),) if isinstance(acc, SocialAccount) else (acc.page_id, acc.instagram_id)


@transaction.atomic
def record(acc, *, network: str, external_id, post_id="", text="", author_name="", author_ref="", posted_at=None,
           hidden: bool | None = None, parent_ref="") -> Comment | None:
    """RG04 — One comment read on the network: created once, updated when it was edited or hidden."""
    external_id = str(external_id or "")[:120]
    if not external_id:
        return None
    text = str(text or "")
    mine = through(acc)
    old = Comment.objects.filter(external_id=external_id, **mine).first()
    if old:
        changed = text and text != old.text or hidden is not None and hidden != old.hidden
        if changed:
            old.text, old.hidden = text or old.text, old.hidden if hidden is None else hidden
            old.save(update_fields=["text", "hidden", "updated_at"])
        return old
    author_ref = str(author_ref or "")[:60]
    ours = bool(author_ref) and author_ref in own_refs(acc)
    parent = Comment.objects.filter(external_id=str(parent_ref), **mine).first() if parent_ref else None
    parent = root(parent) if parent else None
    pub = (Publication.objects.filter(network=network, post_id=str(post_id), **mine).first() if post_id
           else parent.publication if parent else None)
    c = Comment.objects.create(
        entity_id=acc.entity_id, **mine, network=network, publication=pub, parent=parent, ours=ours,
        post_id=str(post_id or (parent.post_id if parent else ""))[:80], external_id=external_id, text=text,
        author_name=str(author_name or "")[:150], author_ref=author_ref, posted_at=posted_at or timezone.now(),
        hidden=bool(hidden), assignee=parent.assignee if parent else None, state=C.CLOSED if ours else C.NEW)
    if ours:
        if parent:
            _set_state(c, C.ANSWERED)
        return c
    _set_state(c, C.NEW)
    who = c.assignee_id or (pub.scheduled_by_id if pub else None)
    emit("marketing_social_publish.comment_received", c, recipient_ids=[who] if who else [],
         title=f"Commentaire {LABEL[network]} de {c.author_name or 'un visiteur'}")
    return c


def on_change(acc, obj: str, change: dict) -> bool:
    """Hook of the Meta connector (communication_meta.CHANGE_HANDLERS): the comments of a webhook call."""
    v, field = change.get("value") or {}, change.get("field")
    if not is_enabled(M, acc.entity_id):
        return False
    if obj == "page" and field == "feed" and v.get("item") == "comment":
        ref, verb = str(v.get("comment_id") or ""), v.get("verb")
        if verb == "remove":
            Comment.objects.filter(account=acc, external_id=ref).delete()
            return True
        if verb not in ("add", "edit", "edited", "hide", "unhide"):
            return False
        if verb in ("hide", "unhide"):
            Comment.objects.filter(account=acc, external_id=ref).update(hidden=verb == "hide")
            return True
        who = v.get("from") or {}
        post, parent = str(v.get("post_id") or ""), str(v.get("parent_id") or "")
        return record(acc, network="facebook", external_id=ref, post_id=post, text=v.get("message"),
                      author_name=who.get("name"), author_ref=who.get("id"),
                      posted_at=net.when(v.get("created_time")),
                      parent_ref="" if parent == post else parent) is not None
    if obj == "instagram" and field == "comments":
        who = v.get("from") or {}
        return record(acc, network="instagram", external_id=v.get("id"), post_id=(v.get("media") or {}).get("id"),
                      text=v.get("text"), author_name=who.get("username"), author_ref=who.get("id"),
                      parent_ref=v.get("parent_id")) is not None
    return False


def refresh(entity_id: int | None = None) -> tuple[int, list[str]]:
    """RG04 — Read again the comments of the recent posts. Returns (new comments, errors)."""
    pubs = Publication.objects.filter(state=P.PUBLISHED).exclude(post_id="") \
        .select_related("account", "social_account", "content")
    if entity_id:
        pubs = pubs.filter(entity_id=entity_id)
    n, errors = 0, []
    for pub in pubs:
        acc = pub.via
        if not acc.is_active or acc.provider == "demo":
            continue
        if not is_enabled(M, pub.entity_id) or (pub.published_at or pub.updated_at) < timezone.now() - dt.timedelta(
                days=_int("comments_days", pub.entity_id, 30)):
            continue
        try:
            rows = net.comments(acc, pub.network, pub.post_id)
        except net.pv.ProviderError as e:
            errors.append(f"{pub} : {e}"[:300])
            continue
        known = Comment.objects.filter(post_id=pub.post_id, **through(acc))
        before = known.count()
        for row in rows:
            record(acc, network=pub.network, post_id=pub.post_id, **row)
        n += known.count() - before
    return n, errors


def _public(c: Comment) -> None:
    if c.ours:
        raise RuleError("RG05", "This comment is ours.")


def _live(c: Comment):
    if not c.via.is_active:
        raise RuleError("RG05", "This account is disconnected: connect it again.")
    return c.via


def reply(c: Comment, *, actor=None, text: str = "", **_) -> Comment:
    """RG05 — Answer in public, under the comment. Returns our answer."""
    text, top = str(text or "").strip(), root(c)
    if not text:
        raise RuleError("RG05", "Write the answer.", "text")
    try:
        sent = net.reply(_live(c), c.network, top.external_id, text, top.post_id)
    except net.pv.ProviderError as e:
        raise RuleError("RG05", str(e), "text") from e
    acc = c.via
    mine, _created = Comment.objects.get_or_create(external_id=sent[:120], **through(acc), defaults={
        "entity_id": c.entity_id, "network": c.network, "publication": top.publication, "post_id": top.post_id,
        "parent": top, "ours": True, "author_name": acc.name[:150], "text": text, "created_by": actor,
        "author_ref": own_refs(acc)[1 if c.network == "instagram" else 0]})
    if not top.assignee_id and actor:
        _thread(c).update(assignee=actor)
    _set_state(mine, C.ANSWERED)
    mine.refresh_from_db()
    return mine


def _hide(c: Comment, hidden: bool) -> Comment:
    _public(c)
    if c.network == "linkedin":
        raise RuleError("RG05", "LinkedIn cannot hide a comment: delete it on LinkedIn.")
    try:
        net.hide(_live(c), c.network, c.external_id, hidden)
    except net.pv.ProviderError as e:
        raise RuleError("RG05", str(e)) from e
    c.hidden = hidden
    c.save(update_fields=["hidden", "updated_at"])
    return c


def hide(c: Comment, *, actor=None, **_) -> Comment:
    return _hide(c, True)


def unhide(c: Comment, *, actor=None, **_) -> Comment:
    return _hide(c, False)


def assign(c: Comment, *, actor=None, user_id: int = 0, **_) -> Comment:
    """RG06 — Give the thread to a colleague (0: to nobody)."""
    from django.contrib.auth import get_user_model

    user = None
    if str(user_id or "0") != "0":
        user = get_user_model().objects.filter(pk=int(user_id), is_active=True).first() \
            if str(user_id).isdecimal() else None
        if user is None or not has_perm(user, f"{M}.operate", entity_id=c.entity_id):
            raise RuleError("RG06", "This person may not answer the comments of this entity.", "user_id")
    _thread(c).update(assignee=user)
    c.assignee = user
    if user and actor and user.pk != actor.pk:
        emit("marketing_social_publish.comment_assigned", c, recipient_ids=[user.pk],
             title=f"Commentaire à traiter : {root(c).author_name}")
    return c


def close(c: Comment, *, actor=None, **_) -> Comment:
    _set_state(c, C.CLOSED)
    return c


def reopen(c: Comment, *, actor=None, **_) -> Comment:
    _set_state(c, C.NEW)
    return c


def reach(c: Comment) -> str:
    """The e-mail or the phone number written in the thread by the public, if any."""
    texts = [x.text for x in _thread(c).order_by("-posted_at") if not x.ours]
    for pattern in (EMAIL, PHONE):
        for t in texts:
            if m := pattern.search(t):
                return m.group(0)
    return ""


def create_lead(c: Comment, *, actor=None, contact: str = "", **_) -> Comment:
    """RG07 — The interested person becomes a lead of the CRM."""
    from modules.crm import services as crm

    _public(c)
    top = Comment.objects.select_for_update().get(pk=root(c).pk)
    ensure_perm(actor, "crm.add_lead", entity_id=c.entity_id)
    if not is_enabled("crm", c.entity_id):
        raise RuleError("RG07", "The CRM is off for this entity.")
    if top.lead_id:
        raise RuleError("RG07", "This comment already has its lead.")
    contact = str(contact or "").strip() or reach(c)
    if not (EMAIL.fullmatch(contact) or PHONE.fullmatch(contact)):
        raise RuleError("RG07", "Give a phone number or an e-mail: ask for it in your answer.", "contact")
    where = f" sur « {top.publication.content.title} »" if top.publication else ""
    lead = crm.create_lead(
        entity_id=c.entity_id, actor=actor, source_code="social",
        title=f"{c.author_name or 'Visiteur'} — commentaire {LABEL[c.network]}", contact_name=c.author_name,
        description=f"Commentaire {LABEL[c.network]}{where} :\n{c.text}",
        **({"email": contact} if "@" in contact else {"phone": contact}))
    top.lead = lead
    top.save(update_fields=["lead", "updated_at"])
    if c.pk != top.pk:
        c.refresh_from_db()
    return top


def simulate_comment(pub: Publication, *, actor=None, text: str = "", name: str = "", **_) -> Comment:
    """Demonstration accounts only: a visitor comments the post, through the path of the real webhook."""
    acc = pub.via
    if acc.provider != "demo":
        raise RuleError("RG04", "The simulator only works with a demonstration account.")
    if pub.state != P.PUBLISHED:
        raise RuleError("RG04", "Publish it first.")
    ref, who = f"SIM_{uuid.uuid4().hex[:16]}", {"id": f"9{uuid.uuid4().int % 10**12}"}
    text, name = str(text or "").strip() or "Bonjour, quel est le prix ?", str(name or "").strip() or "Client démo"
    if pub.network == "linkedin":
        if is_enabled(M, pub.entity_id):
            record(acc, network="linkedin", external_id=ref, post_id=pub.post_id, text=text, author_name=name)
    elif pub.network == "facebook":
        on_change(acc, "page", {"field": "feed", "value": {
            "item": "comment", "verb": "add", "comment_id": ref, "post_id": pub.post_id, "parent_id": pub.post_id,
            "from": {**who, "name": name}, "message": text, "created_time": int(timezone.now().timestamp())}})
    else:
        on_change(acc, "instagram", {"field": "comments", "value": {
            "id": ref, "media": {"id": pub.post_id}, "from": {**who, "username": name}, "text": text}})
    made = Comment.objects.filter(external_id=ref, **through(acc)).first()
    if made is None:
        raise RuleError("RG04", "Switch the add-on on for this entity first.")
    return made
