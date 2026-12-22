
from __future__ import annotations
import datetime as dt
import hashlib
import json
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from llm_mitigation.config import Config, read_csv, write_csv
from llm_mitigation.prompting import load_template, prompt_files_sha256
from llm_mitigation.providers import Provider, ProviderError, provider_options
from llm_mitigation.run import Cache, cache_key
from llm_mitigation.shortlist import TfIdf, tokens

from .core import (out_file, Vocab, api_schema, check_structure, normalise_answer, dumps, evidence_report, fill_schema,
                   parse_answer, stage_cfg)
# inputs
SUBSETS = ("aiid", "avid", "aiid-gmf", "aiid-nogmf")


def eval_cfg(cfg: Config) -> dict:
    return {"test_fraction": 0.0, "seed": "airkg", "strict_predicates": ["exactMatch", "closeMatch"],
            "lenient_predicates": ["broadMatch"], **(cfg.get("evaluation") or {})}


def labelled(inc: dict) -> bool:
    return inc.get("source") == "aiid" and bool(inc.get("mit_risk_ids", "").strip())


def is_test(cfg: Config, inc: dict) -> bool:
    e = eval_cfg(cfg)
    frac = float(e["test_fraction"])
    if frac <= 0 or not labelled(inc):
        return False
    h = int(hashlib.sha256(f"{e['seed']}|{inc['incident_id']}".encode("utf-8")).hexdigest()[:8], 16)
    return h % 10000 < round(frac * 10000)


def has_gmf(r: dict) -> bool:
    return bool(r.get("gmf_technology") or r.get("gmf_goal") or r.get("gmf_potential_technology"))


def subset_of(r: dict) -> str:
    return ("aiid-gmf" if has_gmf(r) else "aiid-nogmf") if r["source"] == "aiid" else r["source"]


def incident_subsets(cfg: Config) -> dict[str, str]:
    path = cfg.path("incidents")
    return {r["incident_id"]: subset_of(r) for r in read_csv(path)} if path.is_file() else {}


def subset_counts(ids, subsets: dict[str, str]) -> str:
    n = defaultdict(int)
    for i in ids:
        n[subsets.get(i, "unknown")] += 1
    return "; ".join(f"{k} {v}" for k, v in sorted(n.items()))


def load_incidents(cfg: Config) -> list[dict]:
    sc = cfg["scope"]
    per = sc.get("per_source") or {}
    sources = {k.split("-")[0] for k in per} or set(sc["sources"])
    require_gmf = sc.get("aiid_require_gmf") and "aiid-nogmf" not in per
    out = []
    for r in read_csv(cfg.path("incidents")):
        if r["source"] not in sources:
            continue
        if r["source"] == "aiid" and require_gmf and not has_gmf(r):
            continue
        if r["source"] == "avid" and r["record_class"] not in sc.get("avid_record_classes", []):
            continue
        out.append(r)
    if sc.get("sample") == "random":
        seed = sc.get("sample_seed", "")
        out.sort(key=lambda r: hashlib.sha256(f"{seed}|{r['incident_id']}".encode("utf-8")).hexdigest())
    else:
        out.sort(key=lambda r: r["incident_id"])
    if per:
        seen, kept = defaultdict(int), []
        for r in out:
            k = subset_of(r) if subset_of(r) in per else r["source"]
            if seen[k] < per.get(k, 0):
                kept.append(r)
            seen[k] += 1
        out = kept
    return sorted(out, key=lambda r: r["incident_id"])


def load_risks(cfg: Config) -> dict[str, dict]:
    cats = set(cfg["shortlist"]["catalogues"])
    return {r["nexus_id"]: r for r in read_csv(cfg.path("risks")) if r["catalogue"] in cats}


def incident_text(inc: dict) -> str:
    return " ".join(inc[k] for k in ("title", "description", "deployer", "developer", "harmed_parties", "gmf_goal",
                                     "gmf_technology", "gmf_failure", "gmf_potential_technology", "gmf_potential_failure",
                                     "cset_sector", "cset_ai_task", "cset_data_inputs", "avid_artifacts") if inc.get(k))


MIT_DOMAINS = {"1": "Discrimination & toxicity", "2": "Privacy & security", "3": "Misinformation",
               "4": "Malicious actors & misuse", "5": "Human-computer interaction",
               "6": "Socioeconomic & environmental", "7": "AI system safety, failures & limitations"}


def mit_guided(cfg: Config, inc: dict) -> bool:
    """True when the incident's MIT classification is shown and used as its MIT risk candidate
    (shortlist.mit_guidance; test incidents only when shortlist.mit_hold_out_test is false)."""
    sl = cfg["shortlist"]
    if not sl.get("mit_guidance") or not inc.get("mit_risk_ids"):
        return False
    return not (sl.get("mit_hold_out_test", True) and is_test(cfg, inc))


def mit_rows(inc: dict, risks: dict[str, dict]) -> list[tuple[str, str]]:
    rows = []
    for rid in inc["mit_risk_ids"].split():
        r = risks.get(rid)
        code = r["catalogue_identifier"] if r else rid.rsplit("-", 1)[-1]
        rows.append(("MIT risk domain (MIT AI Risk Repository)", f"{code.split('.')[0]} {MIT_DOMAINS.get(code.split('.')[0], '')}".strip()))
        rows.append(("MIT risk subdomain", f"{code} {r['name']}" if r else code))
    rows += [("MIT causal entity", inc.get("mit_entity", "")), ("MIT causal intent", inc.get("mit_intent", "")),
             ("MIT causal timing", inc.get("mit_timing", ""))]
    return rows


def incident_block(inc: dict, extra: list[tuple[str, str]] | None = None) -> str:
    rows = [("id", inc["incident_id"]), ("source", f"{inc['source']} ({inc['record_class']})"), ("title", inc["title"]),
            ("description", inc["description"]), ("date", inc["date"]), ("deployer", inc["deployer"]),
            ("developer", inc["developer"]), ("harmed or nearly harmed parties", inc["harmed_parties"]),
            ("known AI goal (GMF)", inc["gmf_goal"]), ("known AI technology (GMF)", inc["gmf_technology"]),
            ("known technical failure (GMF)", inc["gmf_failure"]),
            ("potential AI technology (GMF)", inc["gmf_potential_technology"]),
            ("potential technical failure (GMF)", inc["gmf_potential_failure"]),
            ("sector of deployment (CSET)", inc["cset_sector"]), ("autonomy level (CSET)", inc["cset_autonomy"]),
            ("AI task (CSET)", inc["cset_ai_task"]), ("data inputs (CSET)", inc["cset_data_inputs"]),
            ("affected artifacts (AVID)", inc["avid_artifacts"]), ("lifecycle stage (AVID)", inc["avid_lifecycle"]),
            ("vulnerability type (AVID)", inc["avid_sep"])] + list(extra or [])
    return "\n".join(f"- {k}: {v}" for k, v in rows if v)


def risks_block(ids: list[str], risks: dict[str, dict], max_desc: int = 400) -> str:
    out = []
    for rid in ids:
        r = risks[rid]
        d = (r.get("description") or "").strip()
        out.append(f"- id: {rid}\n  catalogue: {r['catalogue']} ({r['catalogue_identifier']})\n  name: {r['name']}"
                   + (f"\n  description: {d[:max_desc]}{'...' if len(d) > max_desc else ''}" if d else ""))
    return "\n".join(out) or "(none)"


# shortlist
def build_risk_shortlist(cfg: Config, incidents: list[dict], risks: dict[str, dict]) -> dict[str, list[str]]:
    index = TfIdf({rid: tokens(f"{r['name']} {r.get('description', '')}") for rid, r in risks.items()})
    k = cfg["shortlist"]["k_risks"]
    out = {}
    for inc in incidents:
        q = index.vector(tokens(incident_text(inc)))
        scored = sorted(((round(index.cosine(q, v), 6), rid) for rid, v in index.vecs.items()), key=lambda x: (-x[0], x[1]))
        if cfg["shortlist"].get("mit_guidance"):
            # per catalogue: k non-MIT risks; MIT = the incident's own classification, else the top mit_k
            mit = [rid for s, rid in scored if s > 0 and risks[rid]["catalogue"] == "mit"]
            ids = [rid for s, rid in scored if s > 0 and risks[rid]["catalogue"] != "mit"][:k]
            if mit_guided(cfg, inc):
                ids += [rid for rid in inc["mit_risk_ids"].split() if rid in risks]
            else:
                ids += mit[: int(cfg["shortlist"].get("mit_k", 4))]
            out[inc["incident_id"]] = ids
            continue
        ids = [rid for s, rid in scored if s > 0][:k]
        if cfg["shortlist"].get("always_include_aiid_mit") and not is_test(cfg, inc):  # no label leakage
            for rid in inc["mit_risk_ids"].split():
                if rid in risks and rid not in ids:
                    ids.append(rid)
        out[inc["incident_id"]] = ids
    return out


# cached call
_LOG_LOCK = threading.Lock()


def call(cfg: Config, provider: Provider, cache: Cache, system: str, user: str, schema: dict, check, tag: str,
         log=print, invalid_log: Path | None = None, normalise=None) -> tuple[dict | None, dict, dict]:
    api = api_schema(schema)
    key = cache_key(cfg, system, user, api)
    entry, attempts, cached, err = cache.get(key), 0, True, ""
    data = None
    tidy = normalise or (lambda d: d)
    if entry is not None:
        data = tidy(parse_answer(entry["text"], schema))
    else:
        cached = False
        for attempt in range(1 + int(cfg.get("retries_on_invalid", 1))):
            attempts = attempt + 1
            try:
                res = provider.complete(system, user, api)
            except ProviderError as e:
                err = str(e)
                break
            try:
                data = tidy(parse_answer(res.text, schema))
                problems = check(data)
                if problems:
                    raise ValueError("ontology check: " + "; ".join(problems[:5]))
            except ValueError as e:
                data, err = None, str(e)
                if invalid_log is not None:
                    invalid_log.parent.mkdir(parents=True, exist_ok=True)
                    with _LOG_LOCK, invalid_log.open("a", encoding="utf-8") as fh:
                        fh.write(dumps({"id": tag, "attempt": attempts, "error": err, "text": res.text}) + "\n")
                continue
            entry = {"text": res.text, "model_version": res.model_version, "run_date": dt.date.today().isoformat(),
                     "run_time": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                     "usage": res.usage, "tag": tag, "settings": run_settings(cfg, api)}
            cache.put(key, entry)
            err = ""
            break
    if data is None:
        log(f"  SKIP {tag}: {err}")
    u = (entry or {}).get("usage", {})
    row = {"id": tag, "status": "ok" if data is not None else "skipped", "attempts": attempts, "answer_source": "cache" if cached else "api",
           "input_tokens": u.get("input_tokens", ""), "output_tokens": u.get("output_tokens", ""),
           "model_version": (entry or {}).get("model_version", ""),
           "issues": " | ".join(" ".join(i.split()) for i in (data or {}).get("issues") or []), "message": err}
    return data, entry or {}, row


def run_settings(cfg: Config, api: dict) -> dict:
    return {"provider": cfg["provider"], "model": cfg["model"], "effort": cfg.get("effort"),
            "max_tokens": cfg.get("max_tokens"), "server_side_fallback": bool(cfg.get("server_side_fallback")),
            "temperature": cfg.get("temperature"), "provider_options": provider_options(cfg),
            "schema_sha256": hashlib.sha256(json.dumps(api, sort_keys=True).encode("utf-8")).hexdigest()}


def render(template: Path, mapping: dict) -> tuple[str, str]:
    system, user = load_template(template)
    for k, v in mapping.items():
        system, user = system.replace("{" + k + "}", str(v)), user.replace("{" + k + "}", str(v))
    return system, user


def prompt_sha(cfg: Config) -> str:
    return prompt_files_sha256([cfg.path("prompt_profile"), cfg.path("prompt_abstract")])


# profile stage
def plan_profiles(cfg: Config, vocab: Vocab, limit: int | None = None):
    incidents = load_incidents(cfg)
    risks = load_risks(cfg)
    shortlist = build_risk_shortlist(cfg, incidents, risks)
    base = json.loads(cfg.path("schema_profile").read_text(encoding="utf-8"))
    pc = cfg["profile"]
    common = {"ontology_block": vocab.onto.render(), "element_classes_block": vocab.element_classes_block(),
              "context_values_block": vocab.context_values_block(), "evidence_max_chars": pc["evidence_max_chars"],
              "max_elements": pc["max_elements"], "max_flows": pc["max_flows"], "max_contexts": pc["max_contexts"],
              "max_risks": pc["max_risks"], "stakeholders_block": vocab.stakeholders_block(),
              "max_stakeholders": pc.get("max_stakeholders", 4)}
    for n, inc in enumerate(incidents):
        if limit is not None and n >= limit:
            break
        ids = shortlist[inc["incident_id"]]
        system, user = render(cfg.path("prompt_profile"), {**common, "incident_block": incident_block(inc, mit_rows(inc, risks) if mit_guided(cfg, inc) else None),
                                                           "risks_block": risks_block(ids, risks)})
        schema = fill_schema(base, element_classes=vocab.element_classes, context_classes=vocab.context_classes,
                             existing_ids=vocab.existing_ids(), value_ids=vocab.value_ids(), risk_ids=ids,
                             stakeholder_ids=[i for i, _ in vocab.stakeholders if i not in vocab.stakeholder_grouping],
                             limits={"elements": pc["max_elements"], "flows": pc["max_flows"],
                                     "contexts": pc["max_contexts"], "risks": pc["max_risks"],
                                     "affected_stakeholders": pc.get("max_stakeholders", 4)})
        yield inc, ids, system, user, schema


def run_profiles(cfg: Config, provider: Provider, vocab: Vocab, limit: int | None = None, log=print) -> dict:
    scfg = stage_cfg(cfg, "profile")
    cache, psha, out = Cache(cfg.path("cache_dir")), prompt_sha(cfg), Path(cfg.path("output_dir"))
    rows, raws, logs, stats = [], [], [], defaultdict(int)
    invalid = out_file(cfg, "invalid_profiles.jsonl")
    invalid.unlink(missing_ok=True)
    plan = list(plan_profiles(cfg, vocab, limit))
    one = lambda p: call(scfg, provider, cache, p[2], p[3], p[4],
                         lambda d: check_structure(d, vocab, "failure_point"), p[0]["incident_id"], log, invalid,
                         normalise=lambda d: normalise_answer(d, vocab))
    workers = max(1, int(cfg.get("concurrency") or 1))
    if workers == 1:
        results = [one(p) for p in plan]
    else:
        with ThreadPoolExecutor(workers) as ex:  # order kept
            results = list(ex.map(one, plan))
    for (inc, ids, system, user, schema), (data, entry, lrow) in zip(plan, results):
        lrow["subset"] = subset_of(inc)
        logs.append(lrow)
        stats["cached" if lrow["answer_source"] == "cache" else "called"] += lrow["status"] == "ok"
        if data is None:
            stats["skipped"] += 1
            continue
        try:  # the answer exactly as the model returned it, before normalise_answer and the risk filter below
            raw = json.loads(entry["text"])
        except (KeyError, json.JSONDecodeError):
            raw = entry.get("text", "")
        raws.append({"incident_id": inc["incident_id"], "answer_source": lrow["answer_source"],
                     "model_version": entry.get("model_version", ""), "run_date": entry.get("run_date", ""),
                     "run_time": entry.get("run_time", ""),
                     "usage": entry.get("usage", {}), "prompt_sha256": psha, "raw_answer": raw})
        data["risks"] = [r for r in data["risks"] if r["risk_id"] in ids]
        kept = {r["risk_id"] for r in data["risks"]}
        data["risk_chain"] = [c for c in data.get("risk_chain") or [] if {c["cause"], c["effect"]} <= kept]
        found, total = evidence_report(data, incident_text(inc))
        rows.append({"incident_id": inc["incident_id"], "title": inc["title"], "url": inc["url"],
                     "source": inc["source"], "subset": subset_of(inc), "candidate_risks": ids, "answer": data,
                     "evidence_found": found, "evidence_total": total, "model": scfg["model"],
                     "model_version": entry.get("model_version", ""), "prompt_sha256": psha,
                     "run_date": entry.get("run_date", ""), "run_time": entry.get("run_time", ""),
                     "settings": entry.get("settings", {})})
    out.mkdir(parents=True, exist_ok=True)
    (out_file(cfg, "profiles.jsonl")).write_text("".join(dumps(r) + "\n" for r in rows), encoding="utf-8")
    out_file(cfg, "raw_profiles.jsonl").write_text("".join(dumps(r) + "\n" for r in raws), encoding="utf-8")
    write_csv(out_file(cfg, "profile_log.csv"), list(logs[0].keys()) if logs else ["id"], logs)
    stats["profiles"] = len(rows)
    stats["evidence_found"] = sum(r["evidence_found"] for r in rows)
    stats["evidence_total"] = sum(r["evidence_total"] for r in rows)
    return dict(stats)


def read_jsonl(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


# dry run and estimate
def cached(scfg: Config, cache: Cache, system: str, user: str, schema: dict) -> bool:
    return cache.get(cache_key(scfg, system, user, api_schema(schema))) is not None


def dry_run(cfg: Config, vocab: Vocab, stage: str, limit: int | None = None) -> int:
    folder = Path(cfg.path("output_dir")) / "prompts_preview" / stage
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.md"):
        old.unlink()
    n = 0
    for t in plan_profiles(cfg, vocab, limit):
        item, (system, user, schema) = t[0], t[-3:]
        name = item["incident_id"]
        (folder / f"{name}.md").write_text(
            f"# Prompt preview ({stage}): {name}\n\nmodel: {cfg['model']} | effort: {cfg['effort'][stage]} | "
            f"prompt_sha256: {prompt_sha(cfg)}\n\n## System\n\n{system}\n\n## User\n\n{user}\n\n"
            f"## Response schema (sent as output_config.format)\n\n```json\n{json.dumps(api_schema(schema), indent=2)}\n```\n",
            encoding="utf-8")
        n += 1
    return n


def estimate(cfg: Config, vocab: Vocab, stage: str, limit: int | None = None) -> dict:
    scfg = stage_cfg(cfg, stage)
    est, cache = cfg["estimate"], Cache(cfg.path("cache_dir"))
    calls = n_cached = in_tokens = 0
    for t in plan_profiles(cfg, vocab, limit):
        system, user, schema = t[-3:]
        api = api_schema(schema)
        if cached(scfg, cache, system, user, schema):
            n_cached += 1
            continue
        calls += 1
        in_tokens += round((len(system) + len(user) + len(json.dumps(api))) / est["chars_per_token"])
    per_call = est["answer_tokens_per_call"][stage] + est["thinking_tokens_per_call"][scfg["effort"]]
    out_tokens = calls * per_call
    costs = {m: round(in_tokens / 1e6 * p["input"] + out_tokens / 1e6 * p["output"], 4) for m, p in cfg["pricing"].items()}
    return {"stage": stage, "model": scfg["model"], "effort": scfg["effort"], "calls": calls, "cached_free": n_cached,
            "input_tokens": in_tokens, "output_tokens_assumed": out_tokens, "output_tokens_per_call_assumed": per_call,
            "token_count_method": f"chars/{est['chars_per_token']}", "cost_usd_by_model": costs,
            "cost_usd_configured_model": costs.get(scfg["model"])}
