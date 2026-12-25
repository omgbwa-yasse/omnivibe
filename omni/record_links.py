"""Links that add-ons add to the record page of a generic /apps screen (e.g. « Faire signer » on a contract).

An add-on registers `register("contracts", "contracts", fn)`; fn(user, pk) returns [{label, href}] — empty
when the link does not apply (record not visible to the user, add-on inactive for its entity, wrong state)."""

from __future__ import annotations

from collections.abc import Callable

from django.http import JsonResponse

_LINKS: dict[tuple[str, str], list[Callable]] = {}


def register(module: str, resource: str, fn: Callable) -> None:
    lst = _LINKS.setdefault((module, resource), [])
    if fn not in lst:
        lst.append(fn)


def links(user, module: str, resource: str, pk: str) -> list[dict]:
    out: list[dict] = []
    for fn in _LINKS.get((module, resource), []):
        try:
            out += fn(user, pk) or []
        except Exception:  # noqa: BLE001 - one broken add-on must not break the record page
            continue
    return out


def links_view(request):
    """GET /api/v1/record-links?module=contracts&resource=contracts&id=12"""
    from omni.api import _auth

    if denied := _auth(request):
        return denied
    g = request.GET
    return JsonResponse({"data": links(request.user, g.get("module", ""), g.get("resource", ""), g.get("id", ""))})
