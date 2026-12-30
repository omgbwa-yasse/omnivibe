"""One-click connection of the accounts.

RG08 — the person signs in at the network and chooses the pages there; Omni never sees the password. The answer is
       accepted once back in the same Omni session, for the same person, within ten minutes (signed state).
RG09 — connecting needs the right to manage this add-on; a Meta page also feeds the inbox: it needs
       `communication.admin` too. Disconnecting forgets the authorisation; posts and comments are kept.
"""
from __future__ import annotations

import datetime as dt
import os
import uuid

from django.core import signing
from django.utils import timezone

from addons.communication_meta import oauth as meta
from addons.communication_meta.models import MetaAccount
from addons.communication_meta.providers import ProviderError
from omni.core.permissions import ensure_perm, has_perm
from omni.sector import emit

from . import linkedin
from . import services as s
from .models import SocialAccount

SALT = "omni.marketing_social_publish.connect"
PROVIDERS = {"meta": meta, "linkedin": linkedin}
RIGHTS = {"meta": (f"{s.M}.manage", "communication.admin"), "linkedin": (f"{s.M}.manage",)}
WARN_DAYS = 7


def redirect_uri() -> str:
    web = os.environ.get("OMNI_PUBLIC_WEB_URL") or os.environ.get("OMNI_FRONTEND_URL") or "http://localhost:3000"
    return f"{web.rstrip('/')}/marketing/social/accounts/callback"


def can(user, entity_id: int, provider: str) -> bool:
    return all(has_perm(user, p, entity_id=entity_id) for p in RIGHTS[provider])


def _check(user, entity_id: int, provider: str) -> None:
    if provider not in PROVIDERS:
        raise s.RuleError("RG08", "Unknown network.", "provider")
    for p in RIGHTS[provider]:
        ensure_perm(user, p, entity_id=entity_id)


def start(*, entity_id: int, actor, provider: str) -> str:
    """The address of the login window."""
    _check(actor, entity_id, provider)
    if PROVIDERS[provider].missing():
        raise s.RuleError("RG08", "This network is not set up on this server yet.", "provider")
    state = signing.dumps({"u": actor.pk, "e": entity_id, "p": provider}, salt=SALT)
    return PROVIDERS[provider].authorize_url(redirect_uri(), state)


def finish(*, actor, code: str, state: str) -> tuple[int, list[str]]:
    """(entity, names of the connected pages)."""
    try:
        data = signing.loads(state, salt=SALT, max_age=600)
    except signing.BadSignature:
        data = {}
    if not code or data.get("u") != actor.pk:
        raise s.RuleError("RG08", "This connection has expired. Start again.")
    entity_id, provider = data["e"], data["p"]
    _check(actor, entity_id, provider)
    try:
        if provider == "meta":
            names = [a.name for a in meta.connect(entity_id=entity_id, code=code, redirect_uri=redirect_uri())]
        else:
            names = [a.name for a in _linkedin(entity_id, actor, code)]
    except ProviderError as e:
        raise s.RuleError("RG08", str(e)) from e
    if not names:
        raise s.RuleError("RG08", "No page was given: you must manage a page and choose it in the window.")
    return entity_id, names


def _linkedin(entity_id: int, actor, code: str) -> list[SocialAccount]:
    tokens, until = linkedin.exchange(code, redirect_uri())
    return [SocialAccount.objects.update_or_create(
        entity_id=entity_id, network="linkedin", external_id=ref,
        defaults={"name": name, "provider": "linkedin", "secrets_enc": _sealed(tokens), "expires_at": until,
                  "renewable": bool(tokens["refresh_token"]), "warned_at": None, "is_active": True,
                  "created_by": actor})[0] for ref, name in linkedin.organizations(tokens["access_token"])]


def _sealed(tokens: dict) -> str:
    acc = SocialAccount()
    acc.set_tokens(tokens)
    return acc.secrets_enc


def demo(*, entity_id: int, actor) -> SocialAccount:
    """A LinkedIn page that sends nothing, to try the add-on."""
    _check(actor, entity_id, "linkedin")
    old = SocialAccount.objects.filter(entity_id=entity_id, provider="demo").first()
    if old:
        old.is_active = True
        old.save(update_fields=["is_active", "updated_at"])
        return old
    return SocialAccount.objects.create(entity_id=entity_id, network="linkedin", provider="demo", created_by=actor,
                                        name="Page LinkedIn démo", external_id=f"demo-{uuid.uuid4().hex[:12]}")


def disconnect(*, entity_id: int, actor, ref: str) -> None:
    acc = s.find_account(entity_id, ref)
    if acc is None:
        raise s.RuleError("RG09", "Unknown account.")
    if isinstance(acc, MetaAccount):
        _check(actor, entity_id, "meta")
        meta.disconnect(acc)
        return
    _check(actor, entity_id, "linkedin")
    if acc.provider != "demo":
        acc.set_tokens({})
        acc.expires_at = None
    acc.is_active = False
    acc.save()


def overview(entity_id: int, user) -> dict:
    now = timezone.now()
    rows = [{"ref": s.ref(a), "name": a.name, "networks": s.networks_of(a), "demo": a.provider == "demo",
             "provider": "meta", "ok": a.provider == "demo" or not a.test_error, "error": a.test_error,
             "until": None, "live": a.provider == "demo" or bool(a.verified_at)}
            for a in MetaAccount.objects.filter(entity_id=entity_id, kind="page", is_active=True)]
    for a in SocialAccount.objects.filter(entity_id=entity_id, is_active=True):
        until = None if a.renewable or a.provider == "demo" else a.expires_at
        rows.append({"ref": s.ref(a), "name": a.name, "networks": [a.network], "demo": a.provider == "demo",
                     "provider": a.network, "ok": until is None or until > now, "error": "", "until": until,
                     "live": True})
    return {"accounts": rows, "providers": [
        {"key": k, "ready": not p.missing(), "missing": p.missing() if user.is_superuser else [],
         "can": can(user, entity_id, k)} for k, p in PROVIDERS.items()]}


def warn_expiring() -> int:
    """RG08 — LinkedIn's authorisation lasts 60 days: whoever gave it is told a week before the end, once."""
    n = 0
    limit = timezone.now() + dt.timedelta(days=WARN_DAYS)
    for a in SocialAccount.objects.filter(is_active=True, renewable=False, warned_at=None, expires_at__lt=limit) \
            .exclude(provider="demo"):
        a.warned_at = timezone.now()
        a.save(update_fields=["warned_at", "updated_at"])
        emit("marketing_social_publish.account_expiring", a, recipient_ids=[a.created_by_id] if a.created_by_id else [],
             title=f"Reconnectez {a.name} (LinkedIn) avant le {timezone.localtime(a.expires_at):%d/%m/%Y}")
        n += 1
    return n
