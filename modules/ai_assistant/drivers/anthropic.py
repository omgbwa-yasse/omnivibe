"""Anthropic Messages API."""
from __future__ import annotations

import json

from . import ChatResult, Driver, register


@register
class AnthropicDriver(Driver):
    code = "anthropic"

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}

    def chat(self, *, model, messages, tools=None, temperature=0.2, max_tokens=1024) -> ChatResult:
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        out: list[dict] = []
        for m in messages:
            if m["role"] == "system":
                continue
            if m["role"] == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
                if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                    out[-1]["content"].append(block)
                else:
                    out.append({"role": "user", "content": [block]})
            elif m["role"] == "assistant" and m.get("tool_calls"):
                blocks: list[dict] = [{"type": "text", "text": m["content"]}] if m.get("content") else []
                blocks += [{"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["arguments"]}
                           for c in m["tool_calls"]]
                out.append({"role": "assistant", "content": blocks})
            else:
                out.append({"role": m["role"], "content": m["content"]})
        body: dict = {"model": model, "max_tokens": max_tokens, "temperature": temperature, "messages": out}
        if system:
            body["system"] = system
        if tools:
            body["tools"] = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
                             for t in tools]
        data = self._post(f"{self.base_url}/v1/messages", body, self._headers())
        result = ChatResult(input_tokens=int(data.get("usage", {}).get("input_tokens", 0)),
                            output_tokens=int(data.get("usage", {}).get("output_tokens", 0)))
        for block in data.get("content", []):
            if block.get("type") == "text":
                result.text += block.get("text", "")
            elif block.get("type") == "tool_use":
                args = block.get("input") or {}
                result.tool_calls.append({"id": block["id"], "name": block["name"],
                                          "arguments": args if isinstance(args, dict) else json.loads(args)})
        return result

    def list_models(self) -> list[str]:
        return [m["id"] for m in self._get(f"{self.base_url}/v1/models", self._headers()).get("data", [])]
