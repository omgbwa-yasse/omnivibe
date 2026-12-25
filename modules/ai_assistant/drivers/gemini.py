"""Google Gemini generateContent API."""
from __future__ import annotations

from . import ChatResult, Driver, DriverError, register


@register
class GeminiDriver(Driver):
    code = "gemini"

    def chat(self, *, model, messages, tools=None, temperature=0.2, max_tokens=1024) -> ChatResult:
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        contents: list[dict] = []
        for m in messages:
            if m["role"] == "system":
                continue
            if m["role"] == "tool":
                contents.append({"role": "user", "parts": [{"functionResponse": {
                    "name": m.get("name", ""), "response": {"content": m["content"]}}}]})
            elif m["role"] == "assistant" and m.get("tool_calls"):
                contents.append({"role": "model", "parts": [
                    {"functionCall": {"name": c["name"], "args": c["arguments"]}} for c in m["tool_calls"]]})
            else:
                contents.append({"role": "model" if m["role"] == "assistant" else "user",
                                 "parts": [{"text": m["content"]}]})
        body: dict = {"contents": contents,
                      "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if tools:
            body["tools"] = [{"functionDeclarations": tools}]
        data = self._post(f"{self.base_url}/v1beta/models/{model}:generateContent",
                          body, {"x-goog-api-key": self.api_key})
        try:
            parts = data["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError):
            raise DriverError("unreadable answer") from None
        usage = data.get("usageMetadata") or {}
        result = ChatResult(input_tokens=int(usage.get("promptTokenCount", 0)),
                            output_tokens=int(usage.get("candidatesTokenCount", 0)))
        for i, p in enumerate(parts):
            if "text" in p:
                result.text += p["text"]
            elif "functionCall" in p:
                result.tool_calls.append({"id": f"call_{i}", "name": p["functionCall"]["name"],
                                          "arguments": p["functionCall"].get("args") or {}})
        return result
