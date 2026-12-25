"""Chat Completions protocol: OpenAI, Mistral, Groq, DeepSeek, OpenRouter, Azure OpenAI and the local
servers Ollama (http://localhost:11434/v1), vLLM, LM Studio, llama.cpp server."""
from __future__ import annotations

import json

from . import ChatResult, Driver, DriverError, register


@register
class OpenAICompatibleDriver(Driver):
    code = "openai_compatible"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}

    def chat(self, *, model, messages, tools=None, temperature=0.2, max_tokens=1024) -> ChatResult:
        out: list[dict] = []
        for m in messages:
            if m["role"] == "tool":
                out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
            elif m["role"] == "assistant" and m.get("tool_calls"):
                out.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": [
                    {"id": c["id"], "type": "function",
                     "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                    for c in m["tool_calls"]]})
            else:
                out.append({"role": m["role"], "content": m["content"]})
        body: dict = {"model": model, "messages": out, "temperature": temperature, "max_tokens": max_tokens}
        if tools:
            body["tools"] = [{"type": "function", "function": t} for t in tools]
        data = self._post(f"{self.base_url}/chat/completions", body, self._headers())
        try:
            msg = data["choices"][0]["message"]
        except (KeyError, IndexError):
            raise DriverError("unreadable answer") from None
        usage = data.get("usage") or {}
        result = ChatResult(text=msg.get("content") or "", input_tokens=int(usage.get("prompt_tokens", 0)),
                            output_tokens=int(usage.get("completion_tokens", 0)))
        for c in msg.get("tool_calls") or []:
            raw = c.get("function", {}).get("arguments") or "{}"
            try:
                args = json.loads(raw) if isinstance(raw, str) else raw
            except ValueError:
                args = {}
            result.tool_calls.append({"id": c.get("id", ""), "name": c["function"]["name"], "arguments": args})
        return result

    def list_models(self) -> list[str]:
        return [m["id"] for m in self._get(f"{self.base_url}/models", self._headers()).get("data", [])]
