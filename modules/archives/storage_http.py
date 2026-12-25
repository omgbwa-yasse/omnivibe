"""Shared plumbing for storage providers that speak HTTP (OneDrive, Google Drive, Box, Dropbox, WebDAV).

- one `requests.Session` per provider instance, with timeouts;
- OAuth access tokens cached per (provider, account) until shortly before they expire;
- errors turned into StorageError messages that are readable and never contain a secret.
"""
from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from typing import ClassVar

import requests

from .storage import StorageError, StorageProvider

CHUNK = 256 * 1024
_TOKENS: dict[tuple[str, str], tuple[str, float]] = {}
_LOCK = threading.Lock()


class HttpProvider(StorageProvider):
    timeout: ClassVar[float] = 30.0

    @property
    def http(self) -> requests.Session:
        if not hasattr(self, "_http"):
            self._http = requests.Session()
            self._http.headers["User-Agent"] = "Omni-Archives/1.0"
        return self._http

    # ── OAuth ───────────────────────────────────────────────────────────────────────────
    def account_key(self) -> str:
        """Identifies the account a token belongs to (client id, tenant…); override if needed."""
        return self.opt("client_id") or self.opt("app_key") or self.opt("username")

    def fetch_token(self) -> tuple[str, int]:
        """Return (access_token, expires_in seconds). Override in OAuth providers."""
        raise NotImplementedError

    def token(self) -> str:
        key = (self.name, self.account_key())
        with _LOCK:
            cached = _TOKENS.get(key)
            if cached and cached[1] > time.time() + 60:
                return cached[0]
        token, expires_in = self.fetch_token()
        with _LOCK:
            _TOKENS[key] = (token, time.time() + max(int(expires_in), 120))
        return token

    def auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token()}"}

    # ── requests ────────────────────────────────────────────────────────────────────────
    def call(self, method: str, url: str, action: str, ok: tuple[int, ...] = (), **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        try:
            resp = self.http.request(method, url, **kwargs)
        except requests.RequestException as e:
            raise StorageError(f"{self.label}: {action} failed — service unreachable ({type(e).__name__}).") from e
        if resp.status_code >= 400 and resp.status_code not in ok:
            raise StorageError(f"{self.label}: {action} failed (HTTP {resp.status_code}) — {self._reason(resp)}")
        return resp

    @staticmethod
    def _reason(resp: requests.Response) -> str:
        try:
            body = resp.json()
        except ValueError:
            return (resp.text or resp.reason or "")[:200]
        err = body.get("error") if isinstance(body, dict) else None
        if isinstance(err, dict):
            return str(err.get("message") or err.get("code") or err)[:200]
        if isinstance(body, dict):
            return str(body.get("error_description") or body.get("message") or body.get("error_summary")
                       or err or body)[:200]
        return str(body)[:200]

    def stream(self, method: str, url: str, action: str, **kwargs) -> Iterator[bytes]:
        resp = self.call(method, url, action, stream=True, **kwargs)
        try:
            yield from resp.iter_content(CHUNK)
        finally:
            resp.close()


def clear_token_cache() -> None:
    """For tests and for credential rotation."""
    with _LOCK:
        _TOKENS.clear()
