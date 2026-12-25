"""Payment gateways (SD06). One class per provider, one common interface; an add-on can register more.

Rule H3: a payment is never "succeeded" because the browser came back. Only a notification whose
signature was verified, or a server-to-server check with the provider, changes its status.
"""
from __future__ import annotations

import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from decimal import Decimal

ZERO_DECIMAL = {"XAF", "XOF", "JPY", "KRW", "CLP", "VND", "UGX", "RWF", "GNF", "KMF", "MGA", "BIF", "DJF", "PYG", "VUV"}


class GatewayError(Exception):
    """Provider refused or unreachable (message never contains credentials)."""


class SignatureError(GatewayError):
    """Notification not authentic: rejected."""


@dataclass
class Checkout:
    external_id: str
    redirect_url: str = ""
    instructions: str = ""


@dataclass
class Notice:
    event_id: str
    external_id: str
    status: str            # succeeded | failed | pending | refunded
    kind: str = ""


def minor_units(amount: Decimal, currency: str) -> int:
    return int(amount if currency.upper() in ZERO_DECIMAL else (amount * 100).quantize(Decimal("1")))


class Gateway:
    code = ""
    label = ""
    default_base_url = ""
    credentials: tuple[str, ...] = ()          # names of the secret fields the operator fills in

    def __init__(self, *, secrets: dict, options: dict | None = None, test_mode: bool = True):
        self.secrets = secrets
        self.options = options or {}
        self.test_mode = test_mode
        self.base_url = str(self.options.get("base_url") or self.default_base_url).rstrip("/")

    # interface ---------------------------------------------------------------------------------
    def checkout(self, *, payment, customer_email: str, return_url: str, notify_url: str) -> Checkout:
        raise NotImplementedError

    def parse_notification(self, *, headers: dict[str, str], body: bytes) -> list[Notice]:
        raise NotImplementedError

    def confirm_return(self, *, payment, params: dict) -> str | None:
        """Server-side check when the customer comes back; None = rely on the notification."""
        return None

    def refund(self, *, payment, amount: Decimal) -> str:
        raise GatewayError("refunds are not supported by this gateway")

    def test(self) -> None:
        """Connection test with the credentials (raises GatewayError)."""

    # HTTP --------------------------------------------------------------------------------------
    def _request(self, method: str, path: str, *, data: bytes | None = None, headers: dict | None = None,
                 timeout: int = 20) -> dict:
        url = path if path.startswith("http") else f"{self.base_url}{path}"
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"User-Agent": "Omni-Billing/1", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 — provider URL
                raw = resp.read()
        except urllib.error.HTTPError as e:
            raise GatewayError(f"HTTP {e.code}: {e.read()[:200].decode('utf-8', 'replace')}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise GatewayError(f"connection failed: {getattr(e, 'reason', e)}") from None
        try:
            return json.loads(raw or b"{}")
        except ValueError:
            raise GatewayError("unreadable answer") from None

    def _json(self, method: str, path: str, body: dict | None, headers: dict | None = None) -> dict:
        return self._request(method, path, data=json.dumps(body).encode() if body is not None else None,
                             headers={"Content-Type": "application/json", **(headers or {})})

    def _form(self, path: str, fields: dict, headers: dict | None = None) -> dict:
        return self._request("POST", path, data=urllib.parse.urlencode(fields).encode(),
                             headers={"Content-Type": "application/x-www-form-urlencoded", **(headers or {})})

    @staticmethod
    def _basic(user: str, password: str) -> str:
        return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()


_GATEWAYS: dict[str, type[Gateway]] = {}


def register(cls: type[Gateway]) -> type[Gateway]:
    _GATEWAYS[cls.code] = cls
    return cls


def get_class(code: str) -> type[Gateway]:
    try:
        return _GATEWAYS[code]
    except KeyError:
        raise GatewayError(f"unknown gateway: {code}") from None


def all_classes() -> list[type[Gateway]]:
    return [_GATEWAYS[k] for k in sorted(_GATEWAYS)]


from . import cinetpay, flutterwave, paypal, stripe, transfer  # noqa: E402,F401 — built-in gateways
