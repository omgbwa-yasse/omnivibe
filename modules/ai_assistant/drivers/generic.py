"""Generic HTTP: POST {"model", "messages"} to the base URL, read the text at `options.response_path`
(dotted, e.g. "choices.0.message.content"). No tools. For services that follow no known protocol."""
from __future__ import annotations

from . import ChatResult, Driver, DriverError, register


@register
class GenericHttpDriver(Driver):
    code = "http_generic"

    def chat(self, *, model, messages, tools=None, temperature=0.2, max_tokens=1024) -> ChatResult:
        headers = {str(k): str(v) for k, v in (self.options.get("headers") or {}).items()}
        if self.api_key:
            headers.setdefault("Authorization", f"Bearer {self.api_key}")
        data = self._post(self.base_url, {"model": model, "temperature": temperature, "max_tokens": max_tokens,
                                          "messages": [{"role": m["role"], "content": m["content"]}
                                                       for m in messages if m["role"] != "tool"]}, headers)
        value: object = data
        for part in str(self.options.get("response_path", "text")).split("."):
            try:
                value = value[int(part)] if isinstance(value, list) else value[part]  # type: ignore[index]
            except (KeyError, IndexError, ValueError, TypeError):
                raise DriverError("response_path not found in the answer") from None
        return ChatResult(text=str(value))
