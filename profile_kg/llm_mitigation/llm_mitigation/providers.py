from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class ProviderResult:
    text: str                      
    model_version: str            
    stop_reason: str = ""
    usage: dict = field(default_factory=dict)


class ProviderError(RuntimeError):
    ...


class Provider:
    name = "base"

    def with_cfg(self, cfg: dict) -> "Provider":
        return self

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult: 
        raise NotImplementedError


class AnthropicProvider(Provider):
    name = "anthropic"
    FALLBACK_BETA = "server-side-fallback-2026-07-01"
    FALLBACK_MODELS = {"claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2", "claude-fable-5-1"}

    def __init__(self, cfg: dict):
        import anthropic  
        self._anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.cfg = cfg

    def with_cfg(self, cfg: dict) -> "AnthropicProvider":
        import copy
        other = copy.copy(self)
        other.cfg = cfg
        return other

    def _params(self, system: str, user: str, schema: dict) -> dict:
        return dict(
            model=self.cfg["model"],
            max_tokens=self.cfg["max_tokens"],
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.cfg["effort"], "format": {"type": "json_schema", "schema": schema}},
        )

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult:
        a = self._anthropic
        params = self._params(system, user, schema)
        try:
            if self.cfg.get("server_side_fallback") and self.cfg["model"] in self.FALLBACK_MODELS:
                resp = self.client.beta.messages.create(betas=[self.FALLBACK_BETA], fallbacks="default", **params)
            else:
                resp = self.client.messages.create(**params)
        except a.AuthenticationError as e:
            raise SystemExit(f"Anthropic authentication failed ({e.status_code}); set ANTHROPIC_API_KEY") from e
        except a.BadRequestError as e:
            raise ProviderError(f"bad request: {e.message}") from e
        except a.RateLimitError as e:
            raise ProviderError("rate limited after SDK retries") from e
        except a.APIStatusError as e:
            raise ProviderError(f"API error {e.status_code}: {e.message}") from e
        except a.APIConnectionError as e:
            raise ProviderError(f"connection error: {e}") from e
        if resp.stop_reason == "refusal":
            cat = getattr(getattr(resp, "stop_details", None), "category", None)
            raise ProviderError(f"refusal (category {cat})")
        if resp.stop_reason == "max_tokens":
            raise ProviderError("answer truncated at max_tokens")
        text = next((b.text for b in resp.content if b.type == "text"), "")
        u = resp.usage
        usage = {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
                 "request_id": getattr(resp, "_request_id", "") or ""}
        return ProviderResult(text=text, model_version=resp.model, stop_reason=resp.stop_reason, usage=usage)

    def count_tokens(self, system: str, user: str, schema: dict) -> int:
        p = self._params(system, user, schema)
        p.pop("max_tokens")
        p.pop("output_config")
        return self.client.messages.count_tokens(**p).input_tokens


class OpenAICompatibleProvider(Provider):
    """OpenAI compatible chat completions"""
    name = "openai"
    DEFAULTS = {"base_url": None, "api_key_env": "OPENAI_API_KEY", "send_effort": False, "strict": False,
                "max_tokens_param": "max_completion_tokens", "seed": None}

    def __init__(self, cfg: dict, client=None):
        self.cfg = cfg
        self.opts = {**self.DEFAULTS, **(cfg.get("openai") or {})}
        if client is None:
            try:
                import openai
            except ImportError as e:
                raise SystemExit("provider openai needs the openai package: pip install openai") from e
            import os
            env = self.opts["api_key_env"]
            key = os.environ.get(env) if env else None
            if env and not key and not self.opts["base_url"]:
                raise SystemExit(f"set {env} for provider openai")
            client = openai.OpenAI(base_url=self.opts["base_url"], api_key=key or "none")
        self.client = client

    def with_cfg(self, cfg: dict) -> "OpenAICompatibleProvider":
        return OpenAICompatibleProvider(cfg, client=self.client)

    def _params(self, system: str, user: str, schema: dict) -> dict:
        o = self.opts
        p = dict(model=self.cfg["model"],
                 messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                 response_format={"type": "json_schema",
                                  "json_schema": {"name": "answer", "schema": schema, "strict": bool(o["strict"])}})
        p[o["max_tokens_param"]] = self.cfg["max_tokens"]
        if self.cfg.get("temperature") is not None:
            p["temperature"] = self.cfg["temperature"]
        if o["send_effort"] and self.cfg.get("effort"):
            p["reasoning_effort"] = self.cfg["effort"]
        if o["seed"] is not None:
            p["seed"] = o["seed"]
        return p

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult:
        params = self._params(system, user, schema)
        try:
            import openai as o
            errors = (o.AuthenticationError, o.BadRequestError, o.RateLimitError, o.APIStatusError, o.APIConnectionError)
        except ImportError:
            o, errors = None, ()
        try:
            resp = self.client.chat.completions.create(**params)
        except errors as e:
            if isinstance(e, o.AuthenticationError):
                raise SystemExit(f"authentication failed ({e.status_code}); set {self.opts['api_key_env']}") from e
            if isinstance(e, o.APIStatusError):
                raise ProviderError(f"API error {e.status_code}: {e.message}") from e
            raise ProviderError(f"connection error: {e}") from e
        choice = resp.choices[0]
        msg = choice.message
        if getattr(msg, "refusal", None) or choice.finish_reason == "content_filter":
            raise ProviderError(f"refusal ({getattr(msg, 'refusal', None) or choice.finish_reason})")
        if choice.finish_reason == "length":
            raise ProviderError("answer truncated at max_tokens")
        u = resp.usage
        usage = {"input_tokens": getattr(u, "prompt_tokens", 0), "output_tokens": getattr(u, "completion_tokens", 0),
                 "request_id": getattr(resp, "id", "") or "",
                 "system_fingerprint": getattr(resp, "system_fingerprint", "") or ""}
        return ProviderResult(text=msg.content or "", model_version=resp.model or self.cfg["model"],
                              stop_reason=choice.finish_reason or "", usage=usage)


class ReplayProvider(Provider):
    """Reads cached answers only"""
    name = "replay"

    def __init__(self, cfg: dict):
        self.cfg = cfg

    def with_cfg(self, cfg: dict) -> "ReplayProvider":
        return ReplayProvider(cfg)

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult:
        raise SystemExit(f"replay mode: no cached answer for this prompt (provider {self.cfg['provider']}, "
                         f"model {self.cfg['model']}); the cache does not match the prompts, schemas or config")


def provider_options(cfg: dict) -> dict | None:
    """Provider specific config block"""
    return cfg.get(cfg["provider"]) if isinstance(cfg.get(cfg["provider"]), dict) else None


class FakeProvider(Provider):
    name = "fake"

    def __init__(self, cfg: dict | None = None, n: int = 2, responses: list[str] | None = None):
        self.n, self.responses, self.calls = n, list(responses or []), 0

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult:
        self.calls += 1
        if self.responses:
            text = self.responses.pop(0)
        else:
            ids = schema["properties"]["links"]["items"]["properties"]["mitigation_id"].get("enum", [])
            links = [{"mitigation_id": i, "confidence": "medium", "rationale": "Fake rationale."} for i in ids[: self.n]]
            text = json.dumps({"links": links, "issues": []})
        return ProviderResult(text=text, model_version="fake-model-1", stop_reason="end_turn",
                              usage={"input_tokens": len(system + user) // 4, "output_tokens": len(text) // 4})


class ClaudeCodeProvider(Provider):
    """Answers through the Claude Code CLI in headless mode (`claude -p`) instead of the API, so calls use
    the CLI's own login (for example a Claude subscription) rather than API credits.

    The CLI runs with its own context stripped: our system prompt replaces Claude Code's, no tools, no
    MCP servers, no settings files or CLAUDE.md, no saved session, in an empty working folder. The answer
    is constrained with --json-schema like the API's structured output. ANTHROPIC_API_KEY is removed from
    the CLI's environment unless the config block sets use_api_key: true, so a key loaded from .env is
    not used (and billed) by accident.

    Config block (optional), under the provider name:
        claude-code: {binary: claude, timeout: 900, use_api_key: false, extra_args: []}
    """
    name = "claude-code"

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.opts = cfg.get("claude-code") if isinstance(cfg.get("claude-code"), dict) else {}

    def with_cfg(self, cfg: dict) -> "ClaudeCodeProvider":
        return ClaudeCodeProvider(cfg)

    def command(self, system: str, schema: dict) -> list[str]:
        cmd = [self.opts.get("binary", "claude"), "-p", "--output-format", "json",
               "--model", self.cfg["model"], "--system-prompt", system,
               "--json-schema", json.dumps(schema), "--tools", "", "--no-session-persistence",
               "--strict-mcp-config", "--setting-sources", ""]
        if self.cfg.get("effort"):
            cmd += ["--effort", str(self.cfg["effort"])]
        return cmd + list(self.opts.get("extra_args") or [])

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult:
        import os
        import subprocess
        import tempfile
        env = dict(os.environ)
        if not self.opts.get("use_api_key"):
            env.pop("ANTHROPIC_API_KEY", None)
        with tempfile.TemporaryDirectory(prefix="llm-cc-") as tmp:  # empty folder: no CLAUDE.md or project files
            try:
                run = subprocess.run(self.command(system, schema), input=user, capture_output=True, text=True,
                                     cwd=tmp, env=env, timeout=float(self.opts.get("timeout", 900)))
            except FileNotFoundError as e:
                raise SystemExit(f"Claude Code CLI not found ({self.opts.get('binary', 'claude')}); install it or set claude-code.binary") from e
            except subprocess.TimeoutExpired as e:
                raise ProviderError("claude -p timed out") from e
        try:
            out = json.loads(run.stdout)
        except json.JSONDecodeError as e:
            err = (run.stderr or run.stdout or "").strip()[:300]
            raise ProviderError(f"claude -p exit {run.returncode}: {err}") from e
        if out.get("is_error") or run.returncode != 0:
            raise ProviderError(f"claude -p error ({out.get('subtype', run.returncode)}): {str(out.get('result', ''))[:300]}")
        structured = out.get("structured_output")
        text = json.dumps(structured) if structured is not None else str(out.get("result", "")).strip()
        if text.startswith("```"):
            text = text.strip("`").split("\n", 1)[-1].rsplit("```", 1)[0]
        u = out.get("usage") or {}
        models = list((out.get("modelUsage") or {}).keys())
        usage = {"input_tokens": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                 + (u.get("cache_creation_input_tokens") or 0),
                 "output_tokens": u.get("output_tokens") or 0,
                 "cost_usd": out.get("total_cost_usd"), "session_id": out.get("session_id", "")}
        return ProviderResult(text=text, model_version=models[0] if len(models) == 1 else self.cfg["model"],
                              stop_reason=str(out.get("subtype", "")), usage=usage)


PROVIDERS = {"anthropic": AnthropicProvider, "openai": OpenAICompatibleProvider, "fake": FakeProvider,
             "claude-code": ClaudeCodeProvider}


def get_provider(cfg: dict) -> Provider:
    if cfg.get("replay"):
        return ReplayProvider(cfg)
    if cfg["provider"] not in PROVIDERS:
        raise SystemExit(f"unknown provider {cfg['provider']!r} (implemented: {', '.join(PROVIDERS)})")
    return PROVIDERS[cfg["provider"]](cfg)
