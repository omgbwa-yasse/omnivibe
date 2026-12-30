"""LinkedIn company pages: login, posts, comments (versioned REST API, written from the public documentation).

The operator registers one LinkedIn application with the product « Community Management API » (OMNI_LINKEDIN_CLIENT_ID,
OMNI_LINKEDIN_CLIENT_SECRET). LinkedIn keeps a version one year: OMNI_LINKEDIN_VERSION changes it without a release."""
from __future__ import annotations

import datetime as dt
import os
import re
import time
import urllib.parse

import requests
from django.utils import timezone

from addons.communication_meta.providers import ProviderError

ENV = ("OMNI_LINKEDIN_CLIENT_ID", "OMNI_LINKEDIN_CLIENT_SECRET")
VERSION = os.environ.get("OMNI_LINKEDIN_VERSION", "202611")
API = "https://api.linkedin.com/rest"
OAUTH = "https://www.linkedin.com/oauth/v2"
SCOPES = os.environ.get("OMNI_LINKEDIN_SCOPES",
                        "rw_organization_admin w_organization_social r_organization_social")
RESERVED = re.compile(r"[\\|{}@\[\]()<>*_~]|#(?!\w)")     # « little text »: « #word » alone keeps its meaning
MAX_IMAGE = 15 * 1024 * 1024
PAGES = 5
REPLIES = 40                                    # at most 40 threads opened again in one reading of a post


def missing() -> list[str]:
    return [n for n in ENV if not os.environ.get(n)]


def _q(urn: str) -> str:
    return urllib.parse.quote(urn, safe="")


# ── Login ─────────────────────────────────────────────────────────────────────────────────────


def authorize_url(redirect_uri: str, state: str) -> str:
    q = {"response_type": "code", "client_id": os.environ.get("OMNI_LINKEDIN_CLIENT_ID", ""),
         "redirect_uri": redirect_uri, "state": state, "scope": SCOPES}
    return f"{OAUTH}/authorization?{urllib.parse.urlencode(q)}"


def _grant(**data) -> tuple[dict, dt.datetime]:
    """(tokens, end of the access token)."""
    try:
        r = requests.post(f"{OAUTH}/accessToken", timeout=20, data={
            **data, "client_id": os.environ.get("OMNI_LINKEDIN_CLIENT_ID", ""),
            "client_secret": os.environ.get("OMNI_LINKEDIN_CLIENT_SECRET", "")})
        out = r.json() if r.content else {}
    except (requests.RequestException, ValueError) as e:
        raise ProviderError("LinkedIn ne répond pas.") from e
    if r.status_code != 200 or not out.get("access_token"):
        raise ProviderError(f"LinkedIn a refusé l'autorisation : {out.get('error_description') or r.status_code}"[:300])
    return ({"access_token": out["access_token"], "refresh_token": out.get("refresh_token", "")},
            timezone.now() + dt.timedelta(seconds=int(out.get("expires_in") or 3600)))


def exchange(code: str, redirect_uri: str) -> tuple[dict, dt.datetime]:
    return _grant(grant_type="authorization_code", code=code, redirect_uri=redirect_uri)


def _access(acc) -> str:
    tokens = acc.tokens()
    soon = timezone.now() + dt.timedelta(minutes=10)
    if tokens.get("refresh_token") and acc.expires_at and acc.expires_at < soon:
        fresh, acc.expires_at = _grant(grant_type="refresh_token", refresh_token=tokens["refresh_token"])
        tokens = {**tokens, **{k: v for k, v in fresh.items() if v}}
        acc.set_tokens(tokens)
        acc.save(update_fields=["secrets_enc", "expires_at", "updated_at"])
    if not tokens.get("access_token") or acc.expires_at and acc.expires_at <= timezone.now():
        raise ProviderError("L'autorisation LinkedIn a expiré : reconnectez le compte.")
    return tokens["access_token"]


def _call(token: str, method: str, path: str, body: dict | None = None):
    try:
        r = requests.request(method, f"{API}/{path}", json=body, timeout=20, headers={
            "Authorization": f"Bearer {token}", "Linkedin-Version": VERSION, "X-Restli-Protocol-Version": "2.0.0"})
        out = r.json() if r.content else {}
    except requests.RequestException as e:
        raise ProviderError("LinkedIn ne répond pas.") from e
    except ValueError:
        out = {}
    if r.status_code == 401:
        raise ProviderError("LinkedIn a retiré l'autorisation : reconnectez le compte.")
    if r.status_code >= 400:
        raise ProviderError(f"LinkedIn HTTP {r.status_code} : {out.get('message', '')}"[:300])
    return out, r.headers.get("x-restli-id", "")


def organizations(token: str) -> list[tuple[str, str]]:
    """(id, name) of the company pages the person administers."""
    ids: list[str] = []
    for page in range(PAGES):
        out, _id = _call(token, "GET", "organizationAcls?q=roleAssignee&role=ADMINISTRATOR&state=APPROVED&count=100"
                                       f"&start={page * 100}")
        rows = out.get("elements") or []
        ids += [str(r.get("organization") or r.get("organizationTarget") or "").rpartition(":")[2] for r in rows]
        if len(rows) < 100:
            break
    out = []
    for ref in dict.fromkeys(i for i in ids if i.isdecimal()):
        org, _id = _call(token, "GET", f"organizations/{ref}")
        out.append((ref, str(org.get("localizedName") or f"LinkedIn {ref}")[:150]))
    return out


# ── Posts ─────────────────────────────────────────────────────────────────────────────────────


def urn(acc) -> str:
    return f"urn:li:organization:{acc.external_id}"


def _image(acc, token: str, url: str) -> str:
    from django.core.exceptions import ValidationError

    from modules.api.webhooks import download

    try:
        content = download(url, MAX_IMAGE)
    except (OSError, ValueError, ValidationError) as e:
        raise ProviderError("L'image n'a pas pu être lue à cette adresse (https, 15 Mo au plus).") from e
    if not content.startswith((b"\xff\xd8", b"\x89PNG", b"GIF8")):
        raise ProviderError("LinkedIn accepte une image JPEG, PNG ou GIF.")
    out, _id = _call(token, "POST", "images?action=initializeUpload", {"initializeUploadRequest": {"owner": urn(acc)}})
    value = out.get("value") or {}
    target = str(value.get("uploadUrl") or "")
    host = urllib.parse.urlparse(target).hostname or ""
    if not target.startswith("https://") or not host.endswith(".linkedin.com") or not value.get("image"):
        raise ProviderError("LinkedIn n'a pas ouvert l'envoi de l'image.")
    try:
        r = requests.put(target, data=content, timeout=60, headers={"Authorization": f"Bearer {token}"})
    except requests.RequestException as e:
        raise ProviderError("L'envoi de l'image à LinkedIn a échoué.") from e
    if r.status_code >= 400:
        raise ProviderError(f"LinkedIn a refusé l'image ({r.status_code}).")
    for _try in range(6):                       # the post is refused while the image is being prepared
        out, _id = _call(token, "GET", f"images/{_q(value['image'])}")
        if out.get("status") == "AVAILABLE":
            return value["image"]
        if out.get("status") == "PROCESSING_FAILED":
            break
        time.sleep(1)
    raise ProviderError("LinkedIn n'a pas fini de préparer l'image : réessayez dans un instant.")


def publish(acc, *, text: str, image: str = "") -> tuple[str, str]:
    token = _access(acc)
    body: dict = {"author": urn(acc), "commentary": RESERVED.sub(lambda m: "\\" + m.group(0), text),
                  "visibility": "PUBLIC", "lifecycleState": "PUBLISHED", "isReshareDisabledByAuthor": False,
                  "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [],
                                   "thirdPartyDistributionChannels": []}}
    if image:
        body["content"] = {"media": {"id": _image(acc, token, image)}}
    out, ref = _call(token, "POST", "posts", body)
    ref = ref or str(out.get("id") or "")
    if not ref:
        raise ProviderError("LinkedIn n'a pas renvoyé l'identifiant de la publication.")
    return ref, f"https://www.linkedin.com/feed/update/{ref}"


# ── Comments ──────────────────────────────────────────────────────────────────────────────────


def reply(acc, post_id: str, comment: str, text: str) -> str:
    out, ref = _call(_access(acc), "POST", f"socialActions/{_q(comment)}/comments", {
        "actor": urn(acc), "object": post_id, "message": {"text": text}, "parentComment": comment})
    # The id alone is not enough to find the answer again when the comments are read.
    full = str(out.get("commentUrn") or "")
    if not full and (m := re.match(r"urn:li:comment:\((.+),\d+\)$", comment)) and ref:
        full = f"urn:li:comment:({m.group(1)},{ref})"
    if not full:
        raise ProviderError("LinkedIn n'a pas renvoyé l'identifiant de la réponse.")
    return full


def _read(token: str, target: str) -> list[dict]:
    rows: dict[str, dict] = {}
    for page in range(PAGES):
        out, _id = _call(token, "GET", f"socialActions/{_q(target)}/comments?start={page * 100}&count=100")
        found = {str(r["commentUrn"]): r for r in out.get("elements") or [] if r.get("commentUrn")}
        if not set(found) - set(rows):
            break
        rows.update(found)
        if len(found) < 10:                     # below the smallest page LinkedIn gives: this was the last one
            break
    return list(rows.values())


def _row(r: dict, parent: str = "") -> dict:
    who = r.get("actor~") or {}
    at = (r.get("created") or {}).get("time")
    return {"external_id": str(r["commentUrn"]), "text": (r.get("message") or {}).get("text"),
            "author_name": who.get("localizedName")
            or f"{who.get('localizedFirstName', '')} {who.get('localizedLastName', '')}".strip(),
            "author_ref": str(r.get("actor") or ""), "parent_ref": parent,
            "posted_at": dt.datetime.fromtimestamp(at / 1000, tz=dt.UTC) if isinstance(at, (int, float)) else None}


def comments(acc, post_id: str) -> list[dict]:
    """Comments of a post, parents before their replies."""
    token, out, opened = _access(acc), [], 0
    for top in _read(token, post_id):
        out.append(_row(top))
        if (top.get("commentsSummary") or {}).get("aggregatedTotalComments") == 0 or opened >= REPLIES:
            continue
        opened += 1
        out += [_row(r, str(top["commentUrn"])) for r in _read(token, str(top["commentUrn"]))]
    return out
