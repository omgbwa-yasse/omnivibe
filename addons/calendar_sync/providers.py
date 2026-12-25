"""Outside calendars. A change is {external_id, etag, cancelled, title, start, end, all_day, location, description}.

- demo: a simulated outside calendar kept in Omni (`DemoExternalEvent`), editable from the screen.
- google: Google Calendar API v3 (OAuth 2, scope calendar.events, incremental sync with syncToken).
- microsoft: Microsoft Graph (OAuth 2, Calendars.ReadWrite, calendarView/delta).
Google and Microsoft were written from their public documentation; each needs an OAuth application
registered by the operator (client id and secret in the environment, redirect address
<OMNI_PUBLIC_API_URL>/calendar_sync/oauth/<provider>/callback).
"""
from __future__ import annotations

import datetime as dt
import time
import urllib.parse
import uuid

import requests
from django.db.models import Max
from django.utils import timezone

from addons.connectors.services import Provider, ProviderError, env
from omni.core import secrets

TIMEOUT = 30


def _iso(d: dt.datetime) -> str:
    return d.astimezone(dt.UTC).isoformat().replace("+00:00", "Z")


def _parse(s: str) -> dt.datetime:
    s = s.replace("Z", "+00:00")
    if "." in s:                         # Graph gives 7 decimals
        head, _, tail = s.partition(".")
        frac = "".join(c for c in tail if c.isdigit())[:6]
        zone = tail[len("".join(c for c in tail if c.isdigit())):] or "+00:00"
        s = f"{head}.{frac}{zone}"
    d = dt.datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=dt.UTC)


class Demo(Provider):
    code, label, demo = "demo", "Agenda simulé (démonstration)", True
    oauth = False

    def changes(self, link) -> tuple[list[dict], str]:
        from .models import DemoExternalEvent
        since = int(link.cursor or 0)
        rows = DemoExternalEvent.objects.filter(link=link, seq__gt=since).order_by("seq")
        out = [{"external_id": r.external_id, "etag": str(r.version), "cancelled": r.cancelled, "title": r.title,
                "start": r.start, "end": r.end, "all_day": False, "location": r.location, "description": ""}
               for r in rows]
        top = DemoExternalEvent.objects.filter(link=link).aggregate(m=Max("seq"))["m"] or since
        return out, str(top)

    def upsert(self, link, external_id: str | None, ev) -> tuple[str, str]:
        from .models import DemoExternalEvent
        seq = (DemoExternalEvent.objects.filter(link=link).aggregate(m=Max("seq"))["m"] or 0) + 1
        row = DemoExternalEvent.objects.filter(link=link, external_id=external_id).first() if external_id else None
        if row is None:
            row = DemoExternalEvent(link=link, external_id=f"ext-{uuid.uuid4().hex[:10]}")
        else:
            row.version += 1
        row.title, row.start, row.end, row.location, row.cancelled = ev.title, ev.start, ev.end, ev.location, False
        row.seq = seq
        row.save()
        link.cursor = str(seq)           # our own write is not a change to bring back
        return row.external_id, str(row.version)

    def delete(self, link, external_id: str) -> None:
        from .models import DemoExternalEvent
        seq = (DemoExternalEvent.objects.filter(link=link).aggregate(m=Max("seq"))["m"] or 0) + 1
        DemoExternalEvent.objects.filter(link=link, external_id=external_id).update(cancelled=True, seq=seq)
        link.cursor = str(seq)


class _OAuth(Provider):
    oauth = True
    auth_url = token_url = scope = ""
    client_env = secret_env = ""

    def authorize_url(self, redirect_uri: str, state: str) -> str:
        q = {"client_id": env(self.client_env), "redirect_uri": redirect_uri, "response_type": "code",
             "scope": self.scope, "state": state, "access_type": "offline", "prompt": "consent"}
        return f"{self.auth_url}?{urllib.parse.urlencode(q)}"

    def _token(self, data: dict) -> dict:
        r = requests.post(self.token_url, timeout=TIMEOUT, data={
            "client_id": env(self.client_env), "client_secret": env(self.secret_env), **data})
        if r.status_code != 200:
            raise ProviderError(f"{self.label} a refusé l'autorisation ({r.status_code}).")
        t = r.json()
        return {"access_token": t["access_token"], "refresh_token": t.get("refresh_token", ""),
                "expires_at": time.time() + int(t.get("expires_in", 3600)) - 60}

    def exchange(self, code: str, redirect_uri: str) -> dict:
        return self._token({"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri})

    def _access(self, link) -> str:
        creds = secrets.decrypt_json(link.credentials)
        if not creds:
            raise ProviderError("Compte externe non relié.")
        if creds.get("expires_at", 0) < time.time():
            if not creds.get("refresh_token"):
                raise ProviderError("Autorisation expirée : reliez à nouveau le compte.")
            fresh = self._token({"grant_type": "refresh_token", "refresh_token": creds["refresh_token"]})
            creds = {**creds, **{k: v for k, v in fresh.items() if v}}
            link.credentials = secrets.encrypt_json(creds)
            link.save(update_fields=["credentials"])
        return creds["access_token"]

    def _req(self, link, method: str, url: str, **kw):
        r = requests.request(method, url, timeout=TIMEOUT, headers={"Authorization": f"Bearer {self._access(link)}"},
                             **kw)
        if r.status_code == 410:
            return None                  # sync token expired: full sync again
        if r.status_code >= 400 and not (method == "DELETE" and r.status_code == 404):
            raise ProviderError(f"{self.label} a répondu {r.status_code}.")
        return r


class Google(_OAuth):
    code, label = "google", "Google Agenda"
    env = ("OMNI_GOOGLE_CLIENT_ID", "OMNI_GOOGLE_CLIENT_SECRET")
    client_env, secret_env = env
    auth_url = "https://accounts.google.com/o/oauth2/v2/auth"
    token_url = "https://oauth2.googleapis.com/token"
    scope = "https://www.googleapis.com/auth/calendar.events openid email"
    base = "https://www.googleapis.com/calendar/v3/calendars/primary/events"

    def changes(self, link) -> tuple[list[dict], str]:
        params = {"showDeleted": "true", "singleEvents": "true", "maxResults": 250}
        if link.cursor:
            params["syncToken"] = link.cursor
        else:
            params["timeMin"] = _iso(timezone.now() - dt.timedelta(days=30))
        out, token = [], ""
        while True:
            r = self._req(link, "GET", self.base, params=params)
            if r is None:
                link.cursor = ""
                return self.changes(link)
            d = r.json()
            for it in d.get("items", []):
                s, e = it.get("start", {}), it.get("end", {})
                all_day = "date" in s
                start = _parse(s["dateTime"]) if "dateTime" in s else (
                    dt.datetime.fromisoformat(s["date"]).replace(tzinfo=dt.UTC) if s.get("date") else None)
                end = _parse(e["dateTime"]) if "dateTime" in e else (
                    dt.datetime.fromisoformat(e["date"]).replace(tzinfo=dt.UTC) if e.get("date") else None)
                out.append({"external_id": it["id"], "etag": it.get("etag", ""),
                            "cancelled": it.get("status") == "cancelled", "title": it.get("summary", "(sans titre)"),
                            "start": start, "end": end, "all_day": all_day, "location": it.get("location", ""),
                            "description": it.get("description", "")})
            if d.get("nextPageToken"):
                params = {**params, "pageToken": d["nextPageToken"]}
                continue
            token = d.get("nextSyncToken", "")
            break
        return out, token

    def upsert(self, link, external_id, ev) -> tuple[str, str]:
        body = {"summary": ev.title, "location": ev.location, "description": ev.description,
                "start": {"dateTime": _iso(ev.start)}, "end": {"dateTime": _iso(ev.end)}}
        if external_id:
            r = self._req(link, "PUT", f"{self.base}/{urllib.parse.quote(external_id)}", json=body)
        else:
            r = self._req(link, "POST", self.base, json=body)
        d = r.json()
        return d["id"], d.get("etag", "")

    def delete(self, link, external_id: str) -> None:
        self._req(link, "DELETE", f"{self.base}/{urllib.parse.quote(external_id)}")


class Microsoft(_OAuth):
    code, label = "microsoft", "Outlook (Microsoft 365)"
    env = ("OMNI_MICROSOFT_CLIENT_ID", "OMNI_MICROSOFT_CLIENT_SECRET")
    client_env, secret_env = env
    auth_url = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    scope = "offline_access Calendars.ReadWrite User.Read"
    base = "https://graph.microsoft.com/v1.0/me"

    def changes(self, link) -> tuple[list[dict], str]:
        url = link.cursor or (f"{self.base}/calendarView/delta?" + urllib.parse.urlencode({
            "startDateTime": _iso(timezone.now() - dt.timedelta(days=30)),
            "endDateTime": _iso(timezone.now() + dt.timedelta(days=365))}))
        out = []
        while url:
            r = self._req(link, "GET", url)
            if r is None:
                link.cursor = ""
                return self.changes(link)
            d = r.json()
            for it in d.get("value", []):
                removed = "@removed" in it or it.get("isCancelled")
                out.append({"external_id": it["id"], "etag": it.get("@odata.etag", it.get("changeKey", "")),
                            "cancelled": bool(removed), "title": it.get("subject", "(sans titre)"),
                            "start": _parse(it["start"]["dateTime"]) if it.get("start") else None,
                            "end": _parse(it["end"]["dateTime"]) if it.get("end") else None,
                            "all_day": bool(it.get("isAllDay")),
                            "location": (it.get("location") or {}).get("displayName", ""),
                            "description": it.get("bodyPreview", "")})
            if d.get("@odata.nextLink"):
                url = d["@odata.nextLink"]
            else:
                return out, d.get("@odata.deltaLink", "")
        return out, ""

    def upsert(self, link, external_id, ev) -> tuple[str, str]:
        body = {"subject": ev.title, "location": {"displayName": ev.location},
                "body": {"contentType": "text", "content": ev.description},
                "start": {"dateTime": _iso(ev.start)[:-1], "timeZone": "UTC"},
                "end": {"dateTime": _iso(ev.end)[:-1], "timeZone": "UTC"}}
        if external_id:
            r = self._req(link, "PATCH", f"{self.base}/events/{external_id}", json=body)
        else:
            r = self._req(link, "POST", f"{self.base}/events", json=body)
        d = r.json()
        return d["id"], d.get("@odata.etag", d.get("changeKey", ""))

    def delete(self, link, external_id: str) -> None:
        self._req(link, "DELETE", f"{self.base}/events/{external_id}")


PROVIDERS = {"demo": Demo(), "google": Google(), "microsoft": Microsoft()}
