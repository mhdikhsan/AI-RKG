import csv
import json

import pytest

from llm_mitigation import apply as apply_mod
from llm_mitigation import review, run
from llm_mitigation.config import load_inputs, read_csv, write_csv
from llm_mitigation.prompting import api_schema, validation_schema
from llm_mitigation.providers import FakeProvider
from llm_mitigation.shortlist import SHORTLIST_COLS, build_shortlist


def make_shortlist(cfg):
    risks, controls, groups = load_inputs(cfg)
    rows = build_shortlist(risks, controls, groups, cfg["shortlist"]["k"], cfg["shortlist"]["control_fields"])
    write_csv(cfg.path("output_dir") / "shortlist.csv", SHORTLIST_COLS, rows)
    return rows


# ---------------- shortlist
def test_shortlist_deterministic_and_bounded(cfg):
    a, b = make_shortlist(cfg), make_shortlist(cfg)
    assert a == b
    by = {}
    for r in a:
        by.setdefault(r["risk_id"], []).append(r)
    assert all(len(v) <= 3 for v in by.values())
    assert [r["rank"] for r in by["r-injection"]] == list(range(1, len(by["r-injection"]) + 1))
    assert by["r-injection"][0]["mitigation_id"] in {"C0", "C1"}
    assert by["r-privacy"][0]["mitigation_id"] in {"C2", "C5"}


def test_shortlist_scores_sorted_and_positive(cfg):
    for rid in {"r-injection", "r-privacy", "r-owasp"}:
        scores = [float(r["score"]) for r in make_shortlist(cfg) if r["risk_id"] == rid]
        assert scores == sorted(scores, reverse=True)
        assert all(s > 0 for s in scores)


# ---------------- .env loading
def test_load_env_sets_missing_and_keeps_existing(tmp_path, monkeypatch):
    from llm_mitigation.env import load_env
    f = tmp_path / ".env"
    f.write_text('# comment\nAIRISP_TEST_A="from-file"\nexport AIRISP_TEST_B=file-b\nAIRISP_TEST_EMPTY=\nnot a line\n',
                 encoding="utf-8")
    monkeypatch.delenv("AIRISP_TEST_A", raising=False)
    monkeypatch.setenv("AIRISP_TEST_B", "from-shell")
    assert load_env(f) == ["AIRISP_TEST_A"]
    import os
    assert os.environ["AIRISP_TEST_A"] == "from-file" and os.environ["AIRISP_TEST_B"] == "from-shell"
    assert "AIRISP_TEST_EMPTY" not in os.environ
    monkeypatch.delenv("AIRISP_TEST_A")
    assert load_env(tmp_path / "missing.env") == []


# ---------------- schema validation
def test_schema_accepts_valid_and_rejects_invalid(cfg):
    s = validation_schema(cfg, ["C0", "C1"])
    ok = json.dumps({"links": [{"mitigation_id": "C0", "confidence": "high", "rationale": "Blocks it."}]})
    assert run.parse_answer(ok, s)["links"][0]["mitigation_id"] == "C0"
    for bad in ["not json",
                json.dumps({"links": [{"mitigation_id": "C9", "confidence": "high", "rationale": "x"}]}),
                json.dumps({"links": [{"mitigation_id": "C0", "confidence": "sure", "rationale": "x"}]}),
                json.dumps({"links": [{"mitigation_id": "C0", "confidence": "low", "rationale": "x", "extra": 1}]}),
                json.dumps({"links": [{"mitigation_id": "C0", "confidence": "low", "rationale": "x" * 500}]})]:
        with pytest.raises(ValueError):
            run.parse_answer(bad, s)


def test_api_schema_keeps_enum_drops_length_limits(cfg):
    a = api_schema(validation_schema(cfg, ["C0"]))
    item = a["properties"]["links"]["items"]
    assert item["properties"]["mitigation_id"]["enum"] == ["C0"]
    assert "maxItems" not in a["properties"]["links"] and "maxLength" not in item["properties"]["rationale"]
    assert item["additionalProperties"] is False


# ---------------- run, cache, retry
def test_run_uses_cache_and_is_reproducible(cfg):
    make_shortlist(cfg)
    p1 = FakeProvider()
    s1 = run.run(cfg, provider=p1, log=lambda *_: None)
    first = (cfg.path("output_dir") / "candidates.csv").read_bytes()
    assert p1.calls == 3 and s1["called"] == 3
    p2 = FakeProvider()
    s2 = run.run(cfg, provider=p2, log=lambda *_: None)
    assert p2.calls == 0 and s2["cached"] == 3
    assert (cfg.path("output_dir") / "candidates.csv").read_bytes() == first
    rows = read_csv(cfg.path("output_dir") / "candidates.csv")
    assert {r["model_version"] for r in rows} == {"fake-model-1"}
    assert all(len(r["prompt_sha256"]) == 64 and r["decision"] == "" for r in rows)


def test_run_retries_once_then_skips(cfg):
    make_shortlist(cfg)
    run_cfg = cfg
    run_cfg["scope"]["catalogues"] = ["ibm"]                        # one risk
    p = FakeProvider(responses=["{broken", "still not json"])
    stats = run.run(run_cfg, provider=p, log=lambda *_: None)
    assert p.calls == 2 and stats["skipped"] == 1
    assert not list(cfg.path("cache_dir").glob("*.json"))          # invalid answers are never cached
    p2 = FakeProvider(responses=["{broken"])                         # 1st invalid, 2nd valid (generated)
    stats = run.run(run_cfg, provider=p2, log=lambda *_: None)
    assert p2.calls == 2 and stats["called"] == 1


def test_ids_outside_shortlist_rejected(cfg):
    make_shortlist(cfg)
    cfg["scope"]["catalogues"] = ["ibm"]
    ids = {r["mitigation_id"] for r in read_csv(cfg.path("output_dir") / "shortlist.csv") if r["risk_id"] == "r-injection"}
    outside = next(c for c in ["C4", "C5", "C3", "C2"] if c not in ids)
    bad = json.dumps({"links": [{"mitigation_id": outside, "confidence": "high", "rationale": "x"}]})
    p = FakeProvider(responses=[bad, bad])
    stats = run.run(cfg, provider=p, log=lambda *_: None)
    assert stats["skipped"] == 1 and stats["candidates"] == 0
    assert read_csv(cfg.path("output_dir") / "candidates.csv") == []


def test_cache_key_depends_on_provider_and_model(cfg):
    k = run.cache_key(cfg, "s", "u", {})
    cfg["provider"] = "anthropic"
    k2 = run.cache_key(cfg, "s", "u", {})
    cfg["model"] = "claude-haiku-5-5"
    assert len({k, k2, run.cache_key(cfg, "s", "u", {})}) == 3


def test_cache_key_keeps_anthropic_keys_and_adds_provider_options(cfg):
    cfg["provider"] = "anthropic"
    k = run.cache_key(cfg, "s", "u", {})
    cfg["openai"] = {"base_url": "http://localhost:8000/v1"}
    assert run.cache_key(cfg, "s", "u", {}) == k          # openai block ignored for anthropic
    cfg["provider"] = "openai"
    k2 = run.cache_key(cfg, "s", "u", {})
    cfg["openai"] = {"base_url": "http://other-host/v1"}
    assert len({k, k2, run.cache_key(cfg, "s", "u", {})}) == 3


class _FakeOpenAIClient:
    """Records chat completions requests"""

    def __init__(self, content, finish="stop", refusal=None):
        from types import SimpleNamespace as NS
        self.sent = []
        msg = NS(content=content, refusal=refusal)
        resp = NS(choices=[NS(message=msg, finish_reason=finish)], model="gpt-test-2026",
                  usage=NS(prompt_tokens=11, completion_tokens=7), id="req-1", system_fingerprint="fp-1")
        self.chat = NS(completions=NS(create=lambda **kw: (self.sent.append(kw), resp)[1]))


def test_openai_provider_request_and_result(cfg):
    from llm_mitigation.providers import OpenAICompatibleProvider
    cfg["provider"], cfg["model"], cfg["effort"], cfg["temperature"] = "openai", "gpt-test", "high", 0
    cfg["openai"] = {"send_effort": True, "seed": 7}
    client = _FakeOpenAIClient('{"links": [], "issues": []}')
    res = OpenAICompatibleProvider(cfg, client=client).complete("sys", "usr", {"type": "object"})
    sent = client.sent[0]
    assert sent["messages"] == [{"role": "system", "content": "sys"}, {"role": "user", "content": "usr"}]
    assert sent["response_format"]["json_schema"]["schema"] == {"type": "object"}
    assert sent["response_format"]["json_schema"]["strict"] is False
    assert sent["max_completion_tokens"] == cfg["max_tokens"] and sent["reasoning_effort"] == "high"
    assert sent["temperature"] == 0 and sent["seed"] == 7
    assert res.text == '{"links": [], "issues": []}' and res.model_version == "gpt-test-2026"
    assert res.usage["input_tokens"] == 11 and res.usage["output_tokens"] == 7


def test_openai_provider_defaults_send_no_effort(cfg):
    from llm_mitigation.providers import OpenAICompatibleProvider
    cfg["provider"], cfg["openai"] = "openai", {"max_tokens_param": "max_tokens"}
    client = _FakeOpenAIClient("{}")
    OpenAICompatibleProvider(cfg, client=client).complete("s", "u", {})
    sent = client.sent[0]
    assert "reasoning_effort" not in sent and "seed" not in sent and "temperature" not in sent
    assert sent["max_tokens"] == cfg["max_tokens"]


@pytest.mark.parametrize("finish,refusal,msg", [("length", None, "truncated"), ("stop", "no", "refusal"),
                                                ("content_filter", None, "refusal")])
def test_openai_provider_errors(cfg, finish, refusal, msg):
    from llm_mitigation.providers import OpenAICompatibleProvider, ProviderError
    cfg["provider"] = "openai"
    p = OpenAICompatibleProvider(cfg, client=_FakeOpenAIClient("{}", finish=finish, refusal=refusal))
    with pytest.raises(ProviderError, match=msg):
        p.complete("s", "u", {})


def test_openai_run_goes_through_cache(cfg):
    from llm_mitigation.providers import OpenAICompatibleProvider
    make_shortlist(cfg)
    cfg["provider"], cfg["model"] = "openai", "gpt-test"
    client = _FakeOpenAIClient(json.dumps({"links": [], "issues": []}))
    s1 = run.run(cfg, provider=OpenAICompatibleProvider(cfg, client=client), log=lambda *_: None)
    assert s1["called"] == 3 and len(client.sent) == 3
    s2 = run.run(cfg, provider=OpenAICompatibleProvider(cfg, client=client), log=lambda *_: None)
    assert s2["cached"] == 3 and len(client.sent) == 3


def test_replay_reads_cache_and_stops_on_miss(cfg):
    from llm_mitigation.providers import get_provider
    make_shortlist(cfg)
    run.run(cfg, provider=FakeProvider(), log=lambda *_: None)
    cfg["replay"] = True
    assert run.run(cfg, provider=get_provider(cfg), log=lambda *_: None)["cached"] == 3
    cfg["model"] = "another-model"                         # every key misses
    with pytest.raises(SystemExit, match="replay mode"):
        run.run(cfg, provider=get_provider(cfg), log=lambda *_: None)


def test_unknown_provider_lists_implemented(cfg):
    from llm_mitigation.providers import get_provider
    cfg["provider"] = "gemini"
    with pytest.raises(SystemExit, match="anthropic, openai, fake"):
        get_provider(cfg)


def test_dry_run_makes_no_calls(cfg):
    make_shortlist(cfg)
    assert run.dry_run(cfg) == 3
    assert len(list((cfg.path("output_dir") / "prompts_preview").glob("*.md"))) == 3
    assert not cfg.path("cache_dir").exists()


def test_estimate_counts_calls_and_skips_cached(cfg):
    make_shortlist(cfg)
    e = run.estimate(cfg)
    assert e["calls"] == 3 and e["cached_free"] == 0 and e["input_tokens"] > 0
    run.run(cfg, provider=FakeProvider(), log=lambda *_: None)
    assert run.estimate(cfg)["calls"] == 0


# ---------------- review + apply
def _reviewed(cfg, decisions):
    make_shortlist(cfg)
    run.run(cfg, provider=FakeProvider(), log=lambda *_: None)
    sheet = review.export(cfg, force=True)
    rows = read_csv(sheet)
    for r, (rev, dec) in zip(rows, decisions):
        r["reviewer"], r["decision"] = rev, dec
    with open(sheet, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return sheet, rows


def test_apply_keeps_only_accepted(cfg):
    sheet, rows = _reviewed(cfg, [("mi", "accept"), ("mi", "reject"), ("", ""), ("mi", "ACCEPT")])
    stats = apply_mod.apply(cfg, sheet)
    out = read_csv(cfg.path("accepted_out"))
    assert stats["accepted"] == 2 == len(out)
    assert {(o["risk_id"], o["mitigation_id"]) for o in out} == {(rows[0]["risk_id"], rows[0]["mitigation_id"]),
                                                                (rows[3]["risk_id"], rows[3]["mitigation_id"])}
    assert all(o["risk_iri"].startswith("https://w3id.org/airisp/risk/") and o["mitigation_iri"] for o in out)


def test_apply_rejects_bad_sheet(cfg):
    sheet, _ = _reviewed(cfg, [("", "accept")])                    # accept without reviewer
    with pytest.raises(SystemExit):
        apply_mod.apply(cfg, sheet)
    sheet, _ = _reviewed(cfg, [("mi", "maybe")])
    with pytest.raises(SystemExit):
        apply_mod.apply(cfg, sheet)


def test_review_export_protects_decisions(cfg):
    sheet, _ = _reviewed(cfg, [("mi", "accept")])
    with pytest.raises(SystemExit):
        review.export(cfg)
    assert review.export(cfg, force=True) == sheet


def test_claude_code_provider_uses_cli_without_api_key(tmp_path, monkeypatch):
    """The claude-code provider calls `claude -p` with our prompt, schema, no tools, and no API key."""
    import json as _json
    import os
    import sys
    from llm_mitigation.providers import ClaudeCodeProvider, ProviderError
    log = tmp_path / "call.json"
    stub = tmp_path / "claude"
    stub.write_text(f"""#!{sys.executable}
import json, os, sys
json.dump({{"argv": sys.argv[1:], "stdin": sys.stdin.read(), "key": os.environ.get("ANTHROPIC_API_KEY"),
           "cwd": os.getcwd()}}, open({str(log)!r}, "w"))
if os.environ.get("STUB_FAIL"):
    print(json.dumps({{"type": "result", "subtype": "error_max_turns", "is_error": True, "result": "boom"}})); sys.exit(1)
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False, "result": "",
                  "structured_output": {{"links": [], "issues": []}},
                  "usage": {{"input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 7}},
                  "modelUsage": {{"claude-haiku-5-5": {{}}}}, "total_cost_usd": 0.001, "session_id": "s1"}}))
""")
    stub.chmod(0o755)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    cfg = {"provider": "claude-code", "model": "claude-haiku-5-5", "effort": "medium",
           "claude-code": {"binary": str(stub)}}
    res = ClaudeCodeProvider(cfg).complete("SYSTEM", "USER TEXT", {"type": "object"})
    call = _json.loads(log.read_text())
    a = call["argv"]
    assert a[a.index("--system-prompt") + 1] == "SYSTEM" and call["stdin"] == "USER TEXT"
    assert _json.loads(a[a.index("--json-schema") + 1]) == {"type": "object"}
    assert a[a.index("--tools") + 1] == "" and "--no-session-persistence" in a
    assert a[a.index("--model") + 1] == "claude-haiku-5-5" and a[a.index("--effort") + 1] == "medium"
    assert call["key"] is None                                  # the API key is not passed to the CLI
    assert os.path.realpath(call["cwd"]) != os.path.realpath(os.getcwd())    # runs in an empty folder
    assert _json.loads(res.text) == {"links": [], "issues": []}
    assert res.model_version == "claude-haiku-5-5" and res.usage["input_tokens"] == 15 and res.usage["output_tokens"] == 7
    monkeypatch.setenv("STUB_FAIL", "1")
    import pytest as _pytest
    with _pytest.raises(ProviderError):
        ClaudeCodeProvider(cfg).complete("SYSTEM", "USER TEXT", {"type": "object"})
