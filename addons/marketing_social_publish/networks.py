"""What leaves for the networks and what is read from them: Facebook and Instagram through the Meta connector,
LinkedIn through linkedin.py.

A demonstration account sends nothing and answers as Meta would."""
from __future__ import annotations

import urllib.parse
import uuid
from datetime import datetime

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from addons.communication_meta import providers as pv

from . import linkedin

GRAPH = pv.GRAPH
PAGES = 5                                       # at most 5 × 100 comments read again for one post


def _call(account, method: str, path: str, body: dict | None = None) -> dict:
    g = pv.Graph()
    return g._call(method, f"{GRAPH}/{path}", g._token(account), body)


def _q(ref: str) -> str:
    return urllib.parse.quote(str(ref), safe="")


def publish(account, network: str, *, text: str, image: str = "") -> tuple[str, str]:
    """Returns (post id, public link)."""
    if account.provider == "demo":
        pid = f"DEMO_{uuid.uuid4().hex[:12]}"
        return pid, {"instagram": f"https://www.instagram.com/p/{pid}",
                     "linkedin": f"https://www.linkedin.com/feed/update/{pid}"}.get(
                         network, f"https://www.facebook.com/{getattr(account, 'page_id', '') or 'demo'}/posts/{pid}")
    if network == "linkedin":
        return linkedin.publish(account, text=text, image=image)
    if network == "facebook":
        if image:
            out = _call(account, "POST", f"{account.page_id}/photos", {"url": image, "caption": text})
        else:
            out = _call(account, "POST", f"{account.page_id}/feed", {"message": text})
        pid = str(out.get("post_id") or out.get("id") or "")
        if not pid:
            raise pv.ProviderError("Meta n'a pas renvoyé l'identifiant de la publication.")
        return pid, f"https://www.facebook.com/{pid}"
    media = _call(account, "POST", f"{account.instagram_id}/media", {"image_url": image, "caption": text})
    out = _call(account, "POST", f"{account.instagram_id}/media_publish", {"creation_id": media.get("id")})
    pid = str(out.get("id") or "")
    if not pid:
        raise pv.ProviderError("Meta n'a pas renvoyé l'identifiant de la publication.")
    try:                                        # the post is out: a missing link must not make it published twice
        link = str(_call(account, "GET", f"{_q(pid)}?fields=permalink").get("permalink", ""))
    except pv.ProviderError:
        link = ""
    return pid, link


def reply(account, network: str, comment_id: str, text: str, post_id: str = "") -> str:
    if account.provider == "demo":
        return f"DEMO_{uuid.uuid4().hex[:12]}"
    if network == "linkedin":
        return linkedin.reply(account, post_id, comment_id, text)
    edge = "comments" if network == "facebook" else "replies"
    ref = str(_call(account, "POST", f"{_q(comment_id)}/{edge}", {"message": text}).get("id") or "")
    if not ref:
        raise pv.ProviderError("Meta n'a pas renvoyé l'identifiant de la réponse.")
    return ref


def hide(account, network: str, comment_id: str, hidden: bool) -> None:
    if account.provider != "demo":
        _call(account, "POST", _q(comment_id), {"is_hidden" if network == "facebook" else "hide": hidden})


def when(value) -> datetime:
    """Date of Meta: seconds (webhook) or ISO text with +0000 (API)."""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.get_current_timezone())
    try:
        d = parse_datetime(str(value or ""))
    except ValueError:
        d = None
    return d if d is not None and d.tzinfo else timezone.now()


def comments(account, network: str, post_id: str) -> list[dict]:
    """Comments of a post, parents before their replies."""
    if account.provider == "demo":
        return []
    if network == "linkedin":
        return linkedin.comments(account, post_id)
    fields = ("id,message,from,created_time,is_hidden,parent{id}&filter=stream&order=chronological"
              if network == "facebook"
              else "id,text,username,from,timestamp,hidden,replies{id,text,username,from,timestamp,hidden}")
    url, rows = f"{_q(post_id)}/comments?fields={fields}&limit=100", []
    for _page in range(PAGES):
        out = _call(account, "GET", url)
        rows += out.get("data") or []
        nxt = str((out.get("paging") or {}).get("next") or "")
        if not nxt.startswith(GRAPH + "/"):
            break
        url = nxt[len(GRAPH) + 1:]
    if network == "facebook":
        flat = [{"external_id": r.get("id"), "text": r.get("message"), "author_name": (r.get("from") or {}).get("name"),
                 "author_ref": (r.get("from") or {}).get("id"), "posted_at": when(r.get("created_time")),
                 "hidden": bool(r.get("is_hidden")), "parent_ref": (r.get("parent") or {}).get("id")} for r in rows]
        return sorted(flat, key=lambda r: bool(r["parent_ref"]))
    out = []
    for r in rows:
        for c, parent in [(r, None), *((x, r.get("id")) for x in (r.get("replies") or {}).get("data") or [])]:
            who = c.get("from") or {}
            out.append({"external_id": c.get("id"), "text": c.get("text"),
                        "author_name": c.get("username") or who.get("username"), "author_ref": who.get("id"),
                        "posted_at": when(c.get("timestamp")), "hidden": bool(c.get("hidden")), "parent_ref": parent})
    return out
