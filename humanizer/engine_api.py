"""Optional cloud engine: the same prompts and checks as the Ollama engine, but the text is
sent to an online model provider with the user's own API key.

Claude goes through Anthropic's official SDK; OpenAI, DeepSeek, Google Gemini, OpenRouter and any
other service with an OpenAI-compatible endpoint go through their /chat/completions API.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from .engine_llm import LlmEngine, _clean_answer
from .result import Cancelled

PROVIDERS: dict[str, dict] = {
    "anthropic": {"label": "Claude (Anthropic)", "kind": "anthropic", "base": "", "model": "claude-opus-5-5"},
    "openai": {"label": "OpenAI (GPT, Codex)", "kind": "openai", "base": "https://api.openai.com/v1", "model": ""},
    "deepseek": {"label": "DeepSeek", "kind": "openai", "base": "https://api.deepseek.com/v1", "model": "deepseek-chat"},
    "gemini": {"label": "Google Gemini", "kind": "openai",
               "base": "https://generativelanguage.googleapis.com/v1beta/openai", "model": ""},
    "openrouter": {"label": "OpenRouter", "kind": "openai", "base": "https://openrouter.ai/api/v1", "model": ""},
    "custom": {"label": "", "kind": "openai", "base": "", "model": ""},   # any OpenAI-compatible server
}


class ApiError(RuntimeError):
    """Message is a translation key (optionally with |args) or plain text."""


@dataclass
class ApiConnection:
    id: str
    provider: str
    model: str
    base: str = ""
    key: str = field(default="", repr=False)

    @property
    def kind(self) -> str:
        return PROVIDERS.get(self.provider, PROVIDERS["custom"])["kind"]

    @property
    def base_url(self) -> str:
        return (self.base or PROVIDERS.get(self.provider, {}).get("base", "")).rstrip("/")

    @property
    def provider_name(self) -> str:
        """Provider label; for a custom endpoint its host."""
        from urllib.parse import urlparse
        return PROVIDERS.get(self.provider, {}).get("label") or urlparse(self.base_url).netloc or "API"

    @property
    def is_local(self) -> bool:
        from urllib.parse import urlparse
        host = (urlparse(self.base_url).hostname or "") if self.kind == "openai" else ""
        return host in ("localhost", "::1") or host.startswith("127.")

    def label(self, custom_label: str = "API") -> str:
        return f"{self.provider_name} · {self.model}"


# ------------------------------------------------------------------ OpenAI-compatible
def _openai_request(conn: ApiConnection, path: str, payload: dict | None, timeout: float):
    headers = {"Authorization": f"Bearer {conn.key}"} if conn.key else {}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(conn.base_url + path, data=data, headers=headers)
    return urllib.request.urlopen(req, timeout=timeout)


def _http_error(e: urllib.error.HTTPError) -> ApiError:
    body = e.read().decode(errors="ignore")
    try:
        detail = json.loads(body).get("error", {})
        detail = detail.get("message", "") if isinstance(detail, dict) else str(detail)
    except ValueError:
        detail = body[:200]
    if e.code in (401, 403):
        return ApiError("err.api_key")
    if e.code == 404:
        return ApiError("err.api_model")
    if e.code == 429:
        return ApiError("err.api_limit")
    return ApiError(f"API {e.code}: {detail or e.reason}")


def _openai_generate(conn, system, prompt, expect_chars, on_progress, cancelled) -> str:
    payload = {"model": conn.model, "stream": True,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    out: list[str] = []
    try:
        with _openai_request(conn, "/chat/completions", payload, timeout=600) as r:
            for raw in r:
                if cancelled():
                    raise Cancelled()
                line = raw.decode("utf-8", errors="ignore").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    msg = json.loads(data)
                except ValueError:
                    continue
                if msg.get("error"):
                    err = msg["error"]
                    raise ApiError(err.get("message", str(err)) if isinstance(err, dict) else str(err))
                for choice in msg.get("choices", []):
                    piece = (choice.get("delta") or {}).get("content") or ""
                    if piece:
                        out.append(piece)
                on_progress(min(1.0, sum(len(x) for x in out) / max(expect_chars, 1)))
    except urllib.error.HTTPError as e:
        raise _http_error(e) from e
    except urllib.error.URLError as e:
        raise ApiError("err.api_net") from e
    return "".join(out)


def _openai_models(conn) -> list[str]:
    try:
        with _openai_request(conn, "/models", None, timeout=20) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise _http_error(e) from e
    except (urllib.error.URLError, OSError) as e:
        raise ApiError("err.api_net") from e
    items = data.get("data", data.get("models", [])) if isinstance(data, dict) else data
    ids = [m.get("id") or m.get("name", "") for m in items if isinstance(m, dict)]
    return sorted({i.removeprefix("models/") for i in ids if i})


# ------------------------------------------------------------------ Anthropic (Claude)
def _anthropic_client(conn):
    import anthropic

    kw = {"api_key": conn.key, "timeout": 600.0, "max_retries": 2}
    if conn.base:
        kw["base_url"] = conn.base
    return anthropic.Anthropic(**kw)


def _anthropic_call(fn):
    import anthropic

    try:
        return fn()
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
        raise ApiError("err.api_key") from e
    except anthropic.NotFoundError as e:
        raise ApiError("err.api_model") from e
    except anthropic.RateLimitError as e:
        raise ApiError("err.api_limit") from e
    except anthropic.APIConnectionError as e:
        raise ApiError("err.api_net") from e
    except anthropic.APIStatusError as e:
        raise ApiError(f"API {e.status_code}: {e.message}") from e


def _anthropic_generate(conn, system, prompt, expect_chars, on_progress, cancelled) -> str:
    def run():
        out: list[str] = []
        client = _anthropic_client(conn)
        with client.messages.stream(model=conn.model, max_tokens=8000, system=system,
                                    messages=[{"role": "user", "content": prompt}]) as stream:
            for text in stream.text_stream:
                if cancelled():
                    raise Cancelled()
                out.append(text)
                on_progress(min(1.0, sum(len(x) for x in out) / max(expect_chars, 1)))
            final = stream.get_final_message()
        if final.stop_reason == "refusal":
            raise ApiError("err.api_refusal")
        return "".join(b.text for b in final.content if b.type == "text") or "".join(out)

    return _anthropic_call(run)


def _anthropic_models(conn) -> list[str]:
    return _anthropic_call(lambda: sorted(m.id for m in _anthropic_client(conn).models.list()))


# ------------------------------------------------------------------ public API
def list_remote_models(conn: ApiConnection) -> list[str]:
    """Model ids the key gives access to (used to fill the model list in the dialog)."""
    return _anthropic_models(conn) if conn.kind == "anthropic" else _openai_models(conn)


def check_connection(conn: ApiConnection) -> str:
    """Send a tiny request; returns the model's short answer or raises ApiError."""
    engine = ApiEngine(conn)
    return engine._generate("Reply with one word.", "Say OK.", 4, lambda f: None, lambda: False).strip()


class ApiEngine(LlmEngine):
    name = "api"

    def __init__(self, conn: ApiConnection):
        super().__init__(conn.model)
        self.conn = conn

    def _generate(self, system: str, prompt: str, expect_chars: int, on_progress, cancelled,
                  temperature: float = 0.75) -> str:
        if not self.conn.model:
            raise ApiError("err.api_model")
        gen = _anthropic_generate if self.conn.kind == "anthropic" else _openai_generate
        return _clean_answer(gen(self.conn, system, prompt, expect_chars, on_progress, cancelled))
