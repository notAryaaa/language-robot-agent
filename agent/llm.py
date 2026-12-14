"""One small wrapper around LLM providers, so the agent never depends on a specific API.

Messages use one neutral format (OpenAI/Ollama style):
    {"role": "system" | "user" | "assistant" | "tool", "content": str,
     "tool_calls": [ToolCall, ...]   (assistant only),
     "tool_name": str                (tool results only)}
Each provider converts to and from its own API. Providers: Gemini (cloud) and Ollama (local).
"""
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import requests

# USD per million (input, output) tokens, for the cost estimate in the run log.
# Gemini is 0 because we use the free tier; on a paid plan, fill in the current prices.
PRICES = {"ollama": (0.0, 0.0), "gemini": (0.0, 0.0)}

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MAX_RETRIES = 6  # for rate limits and temporary server errors


@dataclass
class ToolCall:
    name: str
    args: dict
    raw: dict = None  # the provider's original message part (Gemini needs it sent back unchanged)


@dataclass
class LLMReply:
    text: str
    tool_calls: list = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0


class LLM:
    def __init__(self, provider, model, ollama_url="http://localhost:11434"):
        if provider not in PRICES:
            raise ValueError(f"Unknown provider '{provider}'. Available: {', '.join(PRICES)}")
        self.provider, self.model, self.ollama_url = provider, model, ollama_url

    def chat(self, messages, tools):
        start = time.time()
        call_provider = {"ollama": self._chat_ollama, "gemini": self._chat_gemini}[self.provider]
        reply = call_provider(messages, tools)
        reply.seconds = time.time() - start
        return reply

    def cost(self, input_tokens, output_tokens):
        price_in, price_out = PRICES[self.provider]
        return input_tokens / 1e6 * price_in + output_tokens / 1e6 * price_out

    # ---------- Ollama ----------
    def _chat_ollama(self, messages, tools):
        payload = {
            "model": self.model,
            "stream": False,
            "options": {"temperature": 0},  # as repeatable as the model allows
            "messages": [_to_ollama(m) for m in messages],
            "tools": [{"type": "function", "function": t} for t in tools],
        }
        try:
            r = requests.post(f"{self.ollama_url}/api/chat", json=payload, timeout=300)
            r.raise_for_status()
        except requests.ConnectionError:
            raise RuntimeError("Cannot reach Ollama. Is it running? Start the Ollama app or run `ollama serve`.")
        data = r.json()
        msg = data["message"]
        calls = [ToolCall(c["function"]["name"], c["function"].get("arguments") or {})
                 for c in msg.get("tool_calls") or []]
        return LLMReply(text=msg.get("content", ""), tool_calls=calls,
                        input_tokens=data.get("prompt_eval_count", 0),
                        output_tokens=data.get("eval_count", 0))

    # ---------- Gemini ----------
    def _chat_gemini(self, messages, tools):
        system = [m["content"] for m in messages if m["role"] == "system"]
        payload = {
            "systemInstruction": {"parts": [{"text": "\n".join(system)}]},
            "contents": _to_gemini([m for m in messages if m["role"] != "system"]),
            "tools": [{"functionDeclarations": tools}],
        }
        data = self._post_gemini(payload)
        candidate = (data.get("candidates") or [{}])[0]
        parts = candidate.get("content", {}).get("parts", [])
        calls = [ToolCall(p["functionCall"]["name"], p["functionCall"].get("args") or {}, raw=p)
                 for p in parts if "functionCall" in p]
        usage = data.get("usageMetadata", {})
        return LLMReply(text="".join(p.get("text", "") for p in parts), tool_calls=calls,
                        input_tokens=usage.get("promptTokenCount", 0),
                        # thinking tokens are generated (and billed) like output tokens
                        output_tokens=usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0))

    def _post_gemini(self, payload):
        """Send one request; wait and retry when rate limited (429) or the server is busy (5xx)."""
        url = GEMINI_URL.format(model=self.model)
        headers = {"x-goog-api-key": _read_key("GEMINI_API_KEY")}
        for attempt in range(MAX_RETRIES):
            r = requests.post(url, headers=headers, json=payload, timeout=120)
            if r.ok:
                return r.json()
            message = r.json().get("error", {}).get("message", r.text) if r.content else ""
            if r.status_code != 429 and r.status_code < 500:
                break  # e.g. a wrong key or bad request: retrying will not help
            # Google often says how long to wait ("Please retry in 12.3s"); otherwise back off.
            hint = re.search(r"retry in ([0-9.]+)s", message)
            wait = min(float(hint.group(1)) + 1 if hint else 2 ** attempt, 65)
            print(f"  (Gemini {'rate limit' if r.status_code == 429 else 'busy'}: waiting {wait:.0f} s)")
            time.sleep(wait)
        raise RuntimeError(f"Gemini request failed ({r.status_code}): {message[:300]}")


def _read_key(name):
    """Read an API key from the environment, or from the git-ignored .env file."""
    if os.environ.get(name):
        return os.environ[name]
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            if line.startswith(f"{name}=") and line.split("=", 1)[1].strip():
                return line.split("=", 1)[1].strip()
    raise RuntimeError(f"{name} is missing. Put it in {ENV_FILE}.")


def _to_gemini(messages):
    """Gemini calls the assistant "model", and wants tool results as functionResponse parts."""
    contents, last_call = [], None
    for m in messages:
        if m["role"] == "tool":
            response = {"name": m["tool_name"], "response": {"result": m["content"]}}
            if last_call and last_call.raw and last_call.raw["functionCall"].get("id"):
                response["id"] = last_call.raw["functionCall"]["id"]  # ties the result to its call
            contents.append({"role": "user", "parts": [{"functionResponse": response}]})
        elif m["role"] == "assistant":
            parts = [{"text": m["content"]}] if m.get("content") else []
            for call in m.get("tool_calls", []):
                parts.append(call.raw or {"functionCall": {"name": call.name, "args": call.args}})
                last_call = call
            contents.append({"role": "model", "parts": parts or [{"text": "(empty reply)"}]})
        else:
            contents.append({"role": "user", "parts": [{"text": m["content"]}]})
    return contents


def _to_ollama(m):
    out = {"role": m["role"], "content": m.get("content", "")}
    if m.get("tool_calls"):
        out["tool_calls"] = [{"function": {"name": c.name, "arguments": c.args}} for c in m["tool_calls"]]
    if m.get("tool_name"):
        out["tool_name"] = m["tool_name"]
    return out
