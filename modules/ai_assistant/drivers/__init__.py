"""Provider drivers (SD01). One common format, one class per protocol family.

Messages: [{"role": "system"|"user"|"assistant"|"tool", "content": str,
            "tool_calls": [{"id", "name", "arguments": dict}],   # assistant asking for tools
            "tool_call_id": str, "name": str}]                    # tool result
Tools:    [{"name", "description", "parameters": JSON Schema}]
Add a family = add a driver class and `register()` it (an add-on can do it).
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class DriverError(Exception):
    """Network error, HTTP error or unreadable answer (message never contains the key)."""


@dataclass
class ChatResult:
    text: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0


class Driver:
    code = ""

    def __init__(self, *, base_url: str, api_key: str = "", options: dict | None = None, timeout: int = 60):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.options = options or {}
        self.timeout = timeout

    def chat(self, *, model: str, messages: list[dict], tools: list[dict] | None = None,
             temperature: float = 0.2, max_tokens: int = 1024) -> ChatResult:
        raise NotImplementedError

    def list_models(self) -> list[str]:
        return []

    # ---- HTTP ---------------------------------------------------------------------------------
    def _post(self, url: str, body: dict, headers: dict[str, str]) -> dict:
        return self._request("POST", url, headers, json.dumps(body).encode())

    def _get(self, url: str, headers: dict[str, str]) -> dict:
        return self._request("GET", url, headers, None)

    def _request(self, method: str, url: str, headers: dict[str, str], data: bytes | None) -> dict:
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json", "User-Agent": "Omni-AI/1", **headers})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310 — admin-configured URL
                return json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode("utf-8", "replace")
            raise DriverError(f"HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise DriverError(f"connection failed: {getattr(e, 'reason', e)}") from None
        except ValueError:
            raise DriverError("unreadable answer") from None


_DRIVERS: dict[str, type[Driver]] = {}


def register(cls: type[Driver]) -> type[Driver]:
    _DRIVERS[cls.code] = cls
    return cls


def get_driver(code: str) -> type[Driver]:
    try:
        return _DRIVERS[code]
    except KeyError:
        raise DriverError(f"unknown driver: {code}") from None


def codes() -> list[str]:
    return sorted(_DRIVERS)


from . import anthropic, gemini, generic, openai_compatible  # noqa: E402,F401 — register the built-in drivers
