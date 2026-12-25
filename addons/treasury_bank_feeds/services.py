"""Link a bank account to a feed, fetch and import its transactions, import CAMT.053 files."""
from __future__ import annotations

import datetime as dt
import logging

from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from modules.treasury import services as treasury
from modules.treasury.models import CashAccount
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from . import camt
from .models import BankFeed
from .providers import PROVIDERS

NAME = "treasury_bank_feeds"
RECONCILE = "treasury.reconcile"
logger = logging.getLogger("omni.treasury_bank_feeds")
CONNECTOR = conn.Connector(name=NAME, label="Relevés bancaires automatiques", perm="treasury.view_treasury",
                           providers=PROVIDERS, href="/treasury/bank-feeds")


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def _account(actor, pk) -> CashAccount:
    a = CashAccount.objects.filter(pk=pk).first()
    if a is None:
        raise ValidationError({"account": "Compte inconnu."})
    ensure_perm(actor, RECONCILE, entity_id=a.entity_id)
    return a


def import_rows(actor, account: CashAccount, rows: list[dict], *, file_name: str, end_balance=None) -> dict:
    """Through module 13's own import (duplicates, rounding, reconciliation, events)."""
    if not rows:
        return {"lines": 0, "new": 0, "duplicates": 0, "matched": 0, "created": 0}
    return treasury.import_statement(actor=actor, account=account, content=camt.to_ofx(rows), fmt="ofx",
                                     file_name=file_name[:200], end_balance=end_balance)


def import_camt(actor, account_pk, data: bytes, file_name: str) -> dict:
    account = _account(actor, account_pk)
    try:
        st = camt.parse(data)
    except camt.CamtError as e:
        raise ValidationError({"file": str(e)}) from None
    if st["currency"] and st["currency"] != account.currency:
        raise ValidationError({"file": f"Le relevé est en {st['currency']}, le compte en {account.currency}."})
    iban = account.account_number.replace(" ", "").upper()
    if st["iban"] and iban and st["iban"].replace(" ", "").upper() != iban:
        raise ValidationError({"file": f"Ce relevé est celui du compte {st['iban']}, pas de {account.name}."})
    return import_rows(actor, account, st["rows"], file_name=f"camt053:{file_name}", end_balance=st["end_balance"])


def link(actor, account_pk, data: dict) -> BankFeed:
    account = _account(actor, account_pk)
    if account.kind != "bank":
        raise ValidationError({"account": "Seul un compte bancaire se relie à un flux."})
    code = conf("provider", account.entity_id)
    ext = str(data.get("external_account") or "").strip()[:120]
    if code != "demo" and not ext:
        raise ValidationError({"external_account": "Identifiant du compte chez l'agrégateur obligatoire."})
    feed, _ = BankFeed.objects.update_or_create(account=account, defaults={
        "entity_id": account.entity_id, "provider": code, "external_account": ext, "active": True,
        "linked_by": actor, "last_error": ""})
    return feed


def unlink(actor, account_pk) -> None:
    BankFeed.objects.filter(account=_account(actor, account_pk)).delete()


def fetch(feed: BankFeed, *, actor=None) -> dict:
    actor = actor or feed.linked_by
    p = PROVIDERS[feed.provider]
    today = timezone.localdate()
    since = (feed.last_until - dt.timedelta(days=3)) if feed.last_until else \
        today - dt.timedelta(days=int(conf("days_back", feed.entity_id)))
    since = max(since, feed.account.opening_date)
    try:
        with conn.call(NAME, feed.entity_id, "relevé", provider=p.code, direction="in") as note:
            rows = p.transactions(feed, since, today)
            note["detail"] = f"{feed.account.name} : {len(rows)} opération(s) du {since:%d/%m} au {today:%d/%m}"
    except ProviderError as e:
        feed.last_error, feed.last_fetch = str(e)[:300], timezone.now()
        feed.save(update_fields=["last_error", "last_fetch"])
        raise ValidationError({"feed": str(e)}) from None
    except Exception:
        feed.last_error, feed.last_fetch = "La banque n'a pas répondu.", timezone.now()
        feed.save(update_fields=["last_error", "last_fetch"])
        raise ValidationError({"feed": feed.last_error}) from None
    report = import_rows(actor, feed.account, rows, file_name=f"flux {p.label} {today:%d/%m/%Y}")
    feed.last_fetch, feed.last_until, feed.last_count, feed.last_error = timezone.now(), today, report["new"], ""
    feed.save(update_fields=["last_fetch", "last_until", "last_count", "last_error"])
    return report


def fetch_now(actor, account_pk) -> dict:
    account = _account(actor, account_pk)
    feed = BankFeed.objects.filter(account=account, active=True).select_related("account").first()
    if feed is None:
        raise ValidationError({"feed": "Ce compte n'est relié à aucun flux."})
    return fetch(feed, actor=actor)


def fetch_all() -> int:
    n = 0
    for feed in BankFeed.objects.filter(active=True).select_related("account", "linked_by"):
        try:
            fetch(feed)
            n += 1
        except Exception:
            logger.exception("bank feed %s", feed.pk)
    return n


def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, "treasury.view_treasury", entity_id=entity_id)
    feeds = {f.account_id: f for f in BankFeed.objects.filter(entity_id=entity_id)}
    from modules.treasury.models import StatementLine
    items = []
    for a in CashAccount.objects.filter(entity_id=entity_id, kind="bank", closed_at__isnull=True).order_by("name"):
        f = feeds.get(a.pk)
        items.append({"id": str(a.pk), "name": a.name, "institution": a.institution, "currency": a.currency,
                      "number": a.account_number,
                      "pending": StatementLine.objects.filter(account=a, movement__isnull=True).count(),
                      "feed": None if f is None else {
                          "provider": f.provider, "external_account": f.external_account, "active": f.active,
                          "last_fetch": f.last_fetch.isoformat() if f.last_fetch else None,
                          "last_count": f.last_count, "error": f.last_error}})
    return {"provider": conf("provider", entity_id), "accounts": items}


def register() -> None:
    conn.register(CONNECTOR)
