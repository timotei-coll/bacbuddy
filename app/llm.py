"""Minimal client for any OpenAI-compatible chat API (OpenRouter by default).

Settings come from the .env file (see .env.example):
    AI_BASE_URL=https://openrouter.ai/api/v1
    AI_API_KEY=...
    AI_MODEL=...                     (see: python -m app.llm models)

The older INFERENCE_* names (from the Vultr version) still work as a fallback.
Semantic-search embeddings live in app/embeddings.py and run locally by default.
"""
import json
import os
import re
import threading
import sys

import requests
from dotenv import load_dotenv

load_dotenv()


def _env(name: str, legacy: str, default: str = "") -> str:
    return os.getenv(name) or os.getenv(legacy) or default


BASE_URL = _env("AI_BASE_URL", "INFERENCE_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
API_KEY = _env("AI_API_KEY", "INFERENCE_API_KEY")
MODEL = _env("AI_MODEL", "INFERENCE_MODEL")
IS_OPENROUTER = "openrouter.ai" in BASE_URL
# Reasoning models can spend the whole token budget "thinking" and return an empty answer,
# so thinking is turned off by default (set AI_DISABLE_THINKING=0 to allow it).
DISABLE_THINKING = _env("AI_DISABLE_THINKING", "INFERENCE_DISABLE_THINKING", "1") != "0"
TIMEOUT = 60


class LLMError(Exception):
    pass


def _headers() -> dict:
    if not API_KEY:
        raise LLMError("Lipsește AI_API_KEY în fișierul .env")
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    if IS_OPENROUTER:
        headers["X-Title"] = "BacBuddy"
    return headers


def list_models() -> list:
    r = requests.get(f"{BASE_URL}/models", headers=_headers(), timeout=TIMEOUT)
    if r.status_code != 200:
        raise LLMError(f"Eroare {r.status_code}: {r.text[:300]}")
    data = r.json().get("data", [])
    return [m.get("id") for m in data if m.get("id")]


_usage = threading.local()          # the token usage of this thread's last call (see last_usage)


def last_usage() -> dict:
    """{"prompt_tokens", "completion_tokens", "cost"?} of the last chat() in this thread."""
    return getattr(_usage, "value", None) or {}


def spent() -> float:
    """Dollars spent so far by this thread's calls (read it before and after a job)."""
    return getattr(_usage, "spent", 0.0)


# only providers that do not keep or train on what is sent (the privacy page promises it)
PRIVATE = {"data_collection": "deny"}
FAST = {"sort": "throughput", **PRIVATE}    # OpenRouter: the fastest provider of the same model (a bit pricier, still <0.1 cent)


def chat(messages: list, temperature: float = 0.2, max_tokens: int = 1500, model: str = "", think: str = "",
         fast: bool = False) -> str:
    """messages may hold images too (OpenAI format: content = [{"type": "image_url", ...}]).
    think = "low" / "medium": let a reasoning model think first (some models require it)."""
    model = model or MODEL
    if not model:
        raise LLMError("Lipsește AI_MODEL în fișierul .env (vezi: python -m app.llm models)")
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if IS_OPENROUTER:                         # fast: a student is waiting for this one
        payload["provider"] = FAST if fast else dict(PRIVATE)
    if think and IS_OPENROUTER:
        payload["reasoning"] = {"effort": think}
    elif DISABLE_THINKING:
        if IS_OPENROUTER:
            payload["reasoning"] = {"enabled": False}
        else:
            payload["chat_template_kwargs"] = {"thinking": False, "enable_thinking": False}
    try:
        r = requests.post(f"{BASE_URL}/chat/completions", headers=_headers(),
                          json=payload, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise LLMError(f"Nu pot contacta serviciul AI: {exc}") from exc
    if r.status_code != 200:
        raise LLMError(f"Eroare AI {r.status_code}: {r.text[:300]}")
    try:
        data = r.json()
        _usage.value = data.get("usage") or {}
        if isinstance(_usage.value.get("cost"), (int, float)):     # dollars, as OpenRouter reports them
            _usage.spent = getattr(_usage, "spent", 0.0) + float(_usage.value["cost"])
        content = data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, ValueError) as exc:
        raise LLMError(f"Răspuns neașteptat de la AI: {r.text[:300]}") from exc
    # Some reasoning models include their hidden thinking; remove it.
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
    return content.strip()


def chat_stream(messages: list, temperature: float = 0.2, max_tokens: int = 1500, model: str = ""):
    """Like chat(), but yields the answer piece by piece as the model writes it (always on the fastest provider)."""
    model = model or MODEL
    if not model:
        raise LLMError("Lipsește AI_MODEL în fișierul .env")
    payload = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens, "stream": True}
    if IS_OPENROUTER:
        payload["provider"] = FAST
    if DISABLE_THINKING:
        if IS_OPENROUTER:
            payload["reasoning"] = {"enabled": False}
        else:
            payload["chat_template_kwargs"] = {"thinking": False, "enable_thinking": False}
    try:
        r = requests.post(f"{BASE_URL}/chat/completions", headers=_headers(), json=payload, timeout=TIMEOUT, stream=True)
    except requests.RequestException as exc:
        raise LLMError(f"Nu pot contacta serviciul AI: {exc}") from exc
    if r.status_code != 200:
        raise LLMError(f"Eroare AI {r.status_code}: {r.text[:300]}")
    r.encoding = "utf-8"
    _usage.value = {}
    with r:
        for line in r.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue                          # keep-alive comments (": OPENROUTER PROCESSING")
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except ValueError:
                continue
            if chunk.get("usage"):
                _usage.value = chunk["usage"]
                if isinstance(chunk["usage"].get("cost"), (int, float)):
                    _usage.spent = getattr(_usage, "spent", 0.0) + float(chunk["usage"]["cost"])
            for ch in chunk.get("choices") or []:
                piece = (ch.get("delta") or {}).get("content")
                if piece:
                    yield piece


def embed(texts: list, model: str) -> list:
    """Embeddings through the same API (only used when EMBED_PROVIDER=api)."""
    try:
        r = requests.post(f"{BASE_URL}/embeddings", headers=_headers(),
                          json={"model": model, "input": texts}, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise LLMError(f"Nu pot contacta serviciul de embeddings: {exc}") from exc
    if r.status_code != 200:
        raise LLMError(f"Eroare embeddings {r.status_code}: {r.text[:300]}")
    try:
        data = sorted(r.json()["data"], key=lambda d: d.get("index", 0))
        return [d["embedding"] for d in data]
    except (KeyError, ValueError, TypeError) as exc:
        raise LLMError(f"Răspuns neașteptat la embeddings: {r.text[:300]}") from exc


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "models":
        for model_id in list_models():
            print(model_id)
    else:
        print(f"{BASE_URL} · {MODEL}")
        print(chat([{"role": "user", "content": "Spune 'salut' în română, într-un cuvânt."}]))


_BAC = __import__("re").compile(r"\b(Bacului|Bacul|BAC|Bac)\b")


def no_bac(text: str, lang: str = "ro") -> str:
    """The exam is never called "Bac" on the site (owner's rule): a model that writes it anyway is corrected
    here, before the text reaches the student. "BacBuddy" is a name and stays."""
    if not text:
        return text
    ro = lang != "en"
    full = {"Bacului": "Bacalaureatului", "Bacul": "Bacalaureatul"} if ro else {}
    return _BAC.sub(lambda m: full.get(m.group(1), "Bacalaureat" if ro else "Baccalaureate"), text)
