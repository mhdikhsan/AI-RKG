
from __future__ import annotations
import datetime as dt
import hashlib
import json
import math
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from rdflib import RDFS, URIRef

from llm_mitigation.config import Config, read_csv, write_csv
from llm_mitigation.prompting import load_template, prompt_files_sha256
from llm_mitigation.providers import Provider, ProviderError, provider_options
from llm_mitigation.run import Cache, cache_key
from llm_mitigation.shortlist import Bm25, TfIdf, tokens

from . import accepted as accepted_mod
from .evaluate import is_test, test_ids
from .core import (out_file, Vocab, api_schema, check_structure, class_text, drop_superclasses, tidy_profile, dumps, element_types, elements_text, evidence_report,
                   fill_schema, level_of, located_at, parse_answer, stage_cfg, structure_text, ARCH, APP)
CONF_RANK = {"high": 0, "medium": 1, "low": 2}
# inputs
SUBSETS = ("aiid", "avid", "aiid-gmf", "aiid-nogmf")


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
        if r["source"] == "aiid" and sc.get("aiid_require_mit") and not r.get("mit_risk_ids", "").strip():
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


def incident_block(inc: dict) -> str:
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
            ("vulnerability type (AVID)", inc["avid_sep"])]
    return "\n".join(f"- {k}: {v}" for k, v in rows if v)


def risks_block(ids: list[str], risks: dict[str, dict], max_desc: int = 400, described=None) -> str:
    out = []
    for rid in ids:
        r = risks[rid]
        d = (r.get("description") or "").strip() if described is None or rid in described else ""
        out.append(f"- id: {rid}\n  catalogue: {r['catalogue']} ({r['catalogue_identifier']})\n  name: {r['name']}"
                   + (f"\n  description: {d[:max_desc]}{'...' if len(d) > max_desc else ''}" if d else ""))
    return "\n".join(out) or "(none)"


# shortlist
def shortlist_scores(cfg: Config, incidents: list[dict], risks: dict[str, dict]) -> dict[str, list[tuple]]:
    """Ranked risks per record with score and MIT label flag"""
    sc = cfg["shortlist"]
    cats = sc.get("description_catalogues")
    text = lambda r: r["name"] + (" " + r.get("description", "") if cats is None or r["catalogue"] in cats else "")
    docs = {rid: tokens(text(r)) for rid, r in risks.items()}
    index = Bm25(docs) if sc.get("scorer", "tfidf") == "bm25" else TfIdf(docs)
    out = {}
    for inc in incidents:
        s = index.scores(tokens(incident_text(inc)))
        top = sorted(((round(v, 6), rid) for rid, v in s.items() if round(v, 6) > 0), key=lambda x: (-x[0], x[1]))
        rows = [(rid, v, False) for v, rid in top[:sc["k_risks"]]]
        if sc.get("always_include_aiid_mit") and not is_test(cfg, inc):  # no label leakage
            have = {r[0] for r in rows}
            rows += [(rid, round(s.get(rid, 0.0), 6), True) for rid in inc.get("mit_risk_ids", "").split()
                     if rid in risks and rid not in have]
        out[inc["incident_id"]] = rows
    return out


def build_risk_shortlist(cfg: Config, incidents: list[dict], risks: dict[str, dict]) -> dict[str, list[str]]:
    return {i: list(dict.fromkeys(r[0] for r in rows)) for i, rows in shortlist_scores(cfg, incidents, risks).items()}


def offered_risks(cfg: Config, ids: list[str], risks: dict[str, dict]) -> tuple[list[str], set | None]:
    """Risks shown to the model and those with description"""
    mode = cfg["shortlist"].get("mode", "top_k")
    if mode == "top_k":
        return ids, None
    rest = sorted((r for r in risks if r not in ids), key=lambda r: (risks[r]["catalogue"], risks[r]["catalogue_identifier"]))
    if mode == "all":
        return sorted(risks, key=lambda r: (risks[r]["catalogue"], risks[r]["catalogue_identifier"])), set()
    if mode == "hybrid":
        return ids + rest, set(ids)
    raise SystemExit(f"unknown shortlist mode {mode!r} (top_k, all, hybrid)")


def write_shortlists(cfg: Config, incidents: list[dict]) -> None:
    rows = [{"incident_id": i, "rank": n, "risk_id": rid, "score": s, "from_mit_label": "yes" if m else "no"}
            for i, lst in shortlist_scores(cfg, incidents, load_risks(cfg)).items()
            for n, (rid, s, m) in enumerate(lst, 1)]
    write_csv(out_file(cfg, "shortlists.csv"), ["incident_id", "rank", "risk_id", "score", "from_mit_label"], rows)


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
        ids, described = offered_risks(cfg, shortlist[inc["incident_id"]], risks)
        system, user = render(cfg.path("prompt_profile"), {**common, "incident_block": incident_block(inc),
                                                           "risks_block": risks_block(ids, risks, described=described)})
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
    rows, logs, stats = [], [], defaultdict(int)
    invalid = out_file(cfg, "invalid_profiles.jsonl")
    invalid.unlink(missing_ok=True)
    plan = list(plan_profiles(cfg, vocab, limit))
    write_shortlists(cfg, [p[0] for p in plan])
    one = lambda p: call(scfg, provider, cache, p[2], p[3], p[4],
                         lambda d: check_structure(d, vocab, "failure_point"), p[0]["incident_id"], log, invalid,
                         normalise=lambda d: tidy_profile(d, vocab))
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
        data["risks"] = [r for r in data["risks"] if r["risk_id"] in ids]
        kept = {r["risk_id"] for r in data["risks"]}
        data["risk_chain"] = [c for c in data.get("risk_chain") or [] if {c["cause"], c["effect"]} <= kept]
        found, total = evidence_report(data, incident_text(inc))
        rows.append({"incident_id": inc["incident_id"], "title": inc["title"], "url": inc["url"],
                     "source": inc["source"], "subset": subset_of(inc), "candidate_risks": ids, "answer": data,
                     "evidence_found": found, "evidence_total": total, "model": scfg["model"],
                     "model_version": entry.get("model_version", ""), "prompt_sha256": psha,
                     "run_date": entry.get("run_date", ""), "settings": entry.get("settings", {})})
    out.mkdir(parents=True, exist_ok=True)
    (out_file(cfg, "profiles.jsonl")).write_text("".join(dumps(r) + "\n" for r in rows), encoding="utf-8")
    write_csv(out_file(cfg, "profile_log.csv"), list(logs[0].keys()) if logs else ["id"], logs)
    stats["profiles"] = len(rows)
    stats["profiled_first_time"] = accepted_mod.update_ledger(cfg, [r["incident_id"] for r in rows])
    stats["evidence_found"] = sum(r["evidence_found"] for r in rows)
    stats["evidence_total"] = sum(r["evidence_total"] for r in rows)
    return dict(stats)


def read_jsonl(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


REG_COLS = ["motif_id", "motif_hash", "motif_level", "architectural_motif_id", "first_seen"]


def registry_path(cfg: Config) -> Path:
    return Path(cfg.path("accepted_dir")) / "motif_ids.csv"


def read_registry(cfg: Config) -> list[dict]:
    rows = read_csv(registry_path(cfg)) if registry_path(cfg).exists() else []
    for r in rows:  # older column names
        r.setdefault("architectural_motif_id", r.pop("general_motif_id", ""))
        r["motif_level"] = level_of(r.get("motif_level"))
    return rows


def next_id(reg: list[dict]) -> str:
    n = max([int(r["motif_id"].split(".")[0][2:]) for r in reg] or [0])
    return f"M-{n + 1:04d}"


def assign_ids(cfg: Config, groups: list[dict]) -> None:
    reg = read_registry(cfg)
    ids = {r["motif_hash"]: r["motif_id"] for r in reg}
    for g in groups:
        h, parent = g["motif_hash"], ids.get(g.pop("parent_hash", ""), "")
        if h not in ids and g["sent_to_llm"] == "yes":
            ids[h] = next_id(reg)
            reg.append({"motif_id": ids[h], "motif_hash": h, "motif_level": g["motif_level"],
                        "architectural_motif_id": parent, "first_seen": dt.date.today().isoformat()})
        g["motif_id"], g["architectural_motif_id"] = ids.get(h, ""), parent
    write_csv(registry_path(cfg), REG_COLS, reg)


# grouping
GROUP_COLS = ["motif_id", "motif_level", "top_risk", "architecture_classes", "shared_context", "architectural_motif_id",
              "number_of_incidents", "incidents_by_subset", "sent_to_llm", "incidents", "motif_hash"]
DEFAULT_APPLICATION_CLASSES = ["Domain", "Task", "DeploymentEnvironment", "AutonomyLevel", "RegulatoryContext"]


def ranked_risks(answer: dict) -> list[str]:
    rs = sorted(enumerate(answer["risks"]), key=lambda x: (CONF_RANK[x[1]["confidence"]], x[0]))
    return list(dict.fromkeys(r["risk_id"] for _, r in rs))


def top_risk(answer: dict) -> str:
    rs = ranked_risks(answer)
    return rs[0] if rs else ""


def risks_per_system(cfg: Config) -> int:
    return max(1, int(cfg["group"].get("risks_per_system", 1)))


def group_risks(cfg: Config, answer: dict) -> list[str]:
    rs = ranked_risks(answer)
    floor = CONF_RANK[cfg["group"].get("extra_risk_min_confidence", "low")]
    conf = {}
    for r in answer["risks"]:
        conf[r["risk_id"]] = min(conf.get(r["risk_id"], 9), CONF_RANK[r["confidence"]])
    return (rs[:1] + [r for r in rs[1:] if conf[r] <= floor])[:risks_per_system(cfg)]  # main risk always


GROUP_LEVEL = ("PersonalData", "Agent", "Model", "Process", "Data")  # first match wins


def group_classes(vocab: Vocab) -> dict[str, str]:
    o, out = vocab.onto, {}
    for c in vocab.element_classes:
        sup = {c} | {o.local(x) for x in o.g.transitive_objects(o.iri(c), RDFS.subClassOf) if isinstance(x, URIRef)}
        out[c] = next((t for t in GROUP_LEVEL if t in sup), c)
    return out


def shape_of(answer: dict, level: dict[str, str] | None = None) -> str:
    def kind(e: dict) -> str:
        ks = [(level or {}).get(c, c) for c in element_types(e)]
        return next((k for k in GROUP_LEVEL if k in ks), ks[0])
    return ",".join(sorted({kind(e) for e in answer["elements"]}))


def profile_contexts(answer: dict) -> set[str]:
    return {f"{c['class']}={c['existing']}" for c in answer["contexts"] if c["existing"] != "new"}


def group_profiles(cfg: Config, vocab: Vocab | None = None) -> list[dict]:
    g = cfg["group"]
    level = group_classes(vocab or Vocab())
    shape = lambda a: shape_of(a, level)
    held = test_ids(cfg)
    profiles = [p for p in read_jsonl(out_file(cfg, "profiles.jsonl"))
                if top_risk(p["answer"]) and p["incident_id"] not in held]  # test incidents held out
    min_support = int(g.get("min_support", 1))
    app_min = int(g.get("application_min_support", g.get("specific_min_support", min_support)))
    app_classes = set(g.get("application_context_classes") or g.get("specific_context_classes")
                       or DEFAULT_APPLICATION_CLASSES)

    arch = defaultdict(list)
    for p in profiles:
        for risk in group_risks(cfg, p["answer"]):  # one group per risk
            arch[(risk, shape(p["answer"]))].append(p["incident_id"])
    rows = []
    for (risk, classes), ids in sorted(arch.items()):
        key = "m" + hashlib.sha256(f"{risk}|{classes}".encode()).hexdigest()[:10]
        rows.append({"motif_hash": key, "motif_level": ARCH, "top_risk": risk, "architecture_classes": classes,
                     "shared_context": "", "number_of_incidents": len(ids),
                     "sent_to_llm": "yes" if len(ids) >= min_support else f"no (< min_support {min_support})",
                     "incidents": " ".join(sorted(ids))})
    kept_arch = [r for r in rows if r["sent_to_llm"] == "yes"]

    app = defaultdict(list)
    for p in profiles:
        for ctx in profile_contexts(p["answer"]):
            if ctx.split("=", 1)[0] in app_classes:
                app[(shape(p["answer"]), ctx)].append(p)
    for (classes, ctx), members in sorted(app.items()):
        ids = sorted(p["incident_id"] for p in members)
        risks = defaultdict(int)
        for p in members:
            risks[top_risk(p["answer"])] += 1
        risk = sorted(risks.items(), key=lambda x: (-x[1], x[0]))[0][0]  # most frequent top risk
        overlap = sorted(((len(set(ids) & set(r["incidents"].split())), r["number_of_incidents"], r["motif_hash"], r)
                          for r in kept_arch if r["architecture_classes"] == classes),
                         key=lambda x: (-x[0], -x[1], x[2]))
        parent = overlap[0][3] if overlap and overlap[0][0] else None
        if len(ids) < app_min:
            status = f"no (< application_min_support {app_min})"
        elif parent and sorted(parent["incidents"].split()) == ids:
            status = "no (same incidents as its architectural motif)"
        else:
            status = "yes"
        key = "m" + hashlib.sha256(f"{classes}|{ctx}".encode()).hexdigest()[:10]
        rows.append({"motif_hash": key, "motif_level": APP, "top_risk": risk, "architecture_classes": classes,
                     "shared_context": ctx, "parent_hash": parent["motif_hash"] if parent else "",
                     "number_of_incidents": len(ids), "sent_to_llm": status, "incidents": " ".join(ids)})
    subsets = incident_subsets(cfg)
    for r in rows:
        r["incidents_by_subset"] = subset_counts(r["incidents"].split(), subsets)
    assign_ids(cfg, rows)
    V = accepted_mod
    q, theta = V.policy(cfg)
    log = V.read_votes(cfg)
    timelines = V.motif_timelines(cfg, log)
    items = V.by_item(log)
    for r in rows:
        x = timelines.get(r["motif_id"])
        if r["sent_to_llm"] != "yes" or x is None:
            continue
        if x.active:
            r["sent_to_llm"] = "no (already accepted)"
            continue
        st = V.status_of(items.get((V.MOTIF, r["motif_id"]), []), x.version, r["incidents"].split(), q, theta)
        if st.status == V.REJECTED:
            rep = V.replacement(st)
            r["sent_to_llm"] = ("no (deprecated" + (f", replaced by {rep})" if rep else ")") if x.ever_active
                                else "no (rejected before; no new incidents)")
    write_csv(out_file(cfg, "groups.csv"), GROUP_COLS, rows)
    return rows


def level_block(g: dict, parent: dict | None, group_risk: bool = False) -> str:
    if level_of(g.get("motif_level")) == ARCH:
        if group_risk:
            return (f"Level: **architectural-context-based**. These incidents share one architecture and all report the "
                    f"risk `{g['top_risk']}`. Write the motif of this architecture and this risk: `risk_id` is "
                    f"`{g['top_risk']}` and `contexts` is an empty list.")
        return ("Level: **architectural-context-based**. These incidents share one architecture and the same top risk. "
                "Write the motif of this architecture alone: `contexts` is an empty list.")
    cls, val = g["shared_context"].split("=", 1)
    lines = [f"Level: **application-context-based**. These incidents share the architecture ({g['architecture_classes']}) "
             f"and the application context value `{val}` ({cls}). Write a motif on top of the architectural-context-based one:",
             "- keep the architecture (same element classes and the same uses/produces/participatedIn relations);",
             f"- require the context: class `{cls}`, existing `{val}`, or a broader value of it when the risk does not "
             "need this level (you may add other values that all these incidents share and that the risk needs);",
             "- choose the further risk that this context makes characteristic. It must differ from the risk of the "
             "architectural-context-based motif; if no candidate does, say so in `issues`."]
    if parent:
        a = parent["answer"]
        lines += ["", "The architectural-context-based motif of this architecture (keep its elements and relations):",
                  f"- name: {a['name']}", f"- risk: {a['risk_id']} (choose a different risk)",
                  f"- architecture: {structure_text(a, mark=False)}",
                  f"- risk located at: {elements_text(a, located_at(a))}"]
    else:
        lines += ["", "No architectural-context-based motif of this architecture is available; take the architecture "
                  "the profiles share."]
    return "\n".join(lines)


def level_check(g: dict, parent: dict | None, vocab: Vocab | None = None, group_risk: bool = False):
    if level_of(g.get("motif_level")) == ARCH:
        return lambda d: ([f"an architectural-context-based motif requires no context (got {len(d['contexts'])})"]
                          if d["contexts"] else []) + (
            [f"the risk of this motif must be {g['top_risk']}, the risk these incidents share (got {d['risk_id']})"]
            if group_risk and d["risk_id"] != g["top_risk"] else [])
    cls, val = g["shared_context"].split("=", 1)
    allowed = (vocab.with_ancestors(val) if vocab else {val}) | {val}
    parent_risk = parent["answer"]["risk_id"] if parent else ""

    def check(d: dict) -> list[str]:
        errors = []
        if not any(c["class"] == cls and c["existing"] in allowed for c in d["contexts"]):
            errors.append(f"an application-context-based motif must require the context {cls}={val} or a broader value")
        if parent_risk and d["risk_id"] == parent_risk:
            errors.append(f"risk {parent_risk} is already the risk of the architectural-context-based motif; "
                          "choose the further risk this context makes characteristic")
        return errors
    return check


def match_check(cfg: Config, vocab: Vocab, g: dict, members: list[dict], train: list[dict], risks: dict):
    from .check import candidates, detect
    mc = cfg.get("motif_checks") or {}
    max_share, min_group = float(mc.get("max_match_share", 1)), float(mc.get("min_group_matched", 0))
    if max_share >= 1 and min_group <= 0:
        return lambda d: []

    def check(d: dict) -> list[str]:
        m = {"motif_key": g["motif_id"], "answer": d}
        wide = len(candidates(vocab, train, [m])[g["motif_id"]]) > max_share * len(train)
        pool = train if wide else members  # candidates bound the matches
        limit = math.floor(max_share * len(train))
        hits = detect(vocab, pool, [m], risks, limit if wide else None).get(g["motif_id"], set()) \
            if wide or min_group > 0 else set()
        errors = []
        if wide and len(hits) > limit:
            errors.append(f"the motif matches more than {limit} of {len(train)} incident profiles "
                          f"({max_share:.0%}): it is too generic. Use more specific element classes, or the "
                          "elements and flows that set these incidents apart from other AI systems")
            if min_group > 0:  # stopped early, recheck members
                hits = detect(vocab, members, [m], risks).get(g["motif_id"], set())
        ids = [p["incident_id"] for p in members]
        need = math.ceil(len(ids) * min_group)
        missed = [i for i in ids if i not in hits]
        if len(ids) - len(missed) < need:
            errors.append(f"the motif matches only {len(ids) - len(missed)} of the {len(ids)} profiles of this group "
                          f"(not matched: {', '.join(missed)}); it must match at least {need}. Describe the "
                          "architecture these profiles share, and list them in support")
        return errors
    return check


# abstract stage
def profiles_block(profiles: list[dict]) -> str:
    out = []
    for p in profiles:
        a = p["answer"]
        cls = {e["id"]: e["class"] for e in a["elements"]}
        out.append(f"- incident: {p['incident_id']}\n  title: {p['title']}\n  architecture: {structure_text(a, mark=False)}\n"
                   f"  elements: " + "; ".join(f"{e['id']} {class_text(e, chain=True)} ({e['label']})"
                                               for e in a["elements"]) + "\n"
                   f"  contexts: " + ("; ".join(f"{c['class']}={c['existing'] if c['existing'] != 'new' else c['value']}"
                                               for c in a["contexts"]) or "none") + "\n"
                   f"  failure point: {cls.get(a['failure_point'], 'not stated')}\n"
                   f"  risks: " + ("; ".join(f"{r['risk_id']} ({r['confidence']})" for r in a["risks"]) or "none") + "\n"
                   f"  certainty of the architecture: {a['confidence']}")
    return "\n".join(out)


def plan_motifs(cfg: Config, vocab: Vocab, limit: int | None = None, done: dict | None = None, level: str | None = None):
    done = done if done is not None else {}
    for m in accepted_mod.load(cfg, vocab, {}):
        if not m["deprecated"]:
            done.setdefault(m["motif_key"], m)
    profiles = {p["incident_id"]: p for p in read_jsonl(out_file(cfg, "profiles.jsonl"))}
    groups = read_csv(out_file(cfg, "groups.csv")) if (out_file(cfg, "groups.csv")).exists() else []
    risks = load_risks(cfg)
    base = json.loads(cfg.path("schema_motif").read_text(encoding="utf-8"))
    common = {"ontology_block": vocab.onto.render(), "element_classes_block": vocab.element_classes_block(),
              "context_values_block": vocab.context_values_block(), "max_elements": cfg["profile"]["max_elements"]}
    n, group_risk = 0, risks_per_system(cfg) > 1
    for g in groups:
        if limit is not None and n >= limit:
            break
        if g.get("sent_to_llm", "yes") != "yes":
            continue
        if level and level_of(g.get("motif_level")) != level:
            continue
        members = [profiles[i] for i in g["incidents"].split() if i in profiles][: cfg["group"]["max_profiles_per_call"]]
        if not members:
            continue
        n += 1
        cand = []
        for p in members:
            for r in p["answer"]["risks"]:
                if r["risk_id"] not in cand and r["risk_id"] in risks:
                    cand.append(r["risk_id"])
        parent = done.get(g.get("architectural_motif_id") or g.get("general_motif_id") or "")
        system, user = render(cfg.path("prompt_abstract"), {**common, "risks_block": risks_block(cand, risks),
                                                            "profiles_block": profiles_block(members),
                                                            "level_block": level_block(g, parent, group_risk)})
        schema = fill_schema(base, element_classes=vocab.element_classes, context_classes=vocab.context_classes,
                             existing_ids=vocab.existing_ids(), value_ids=vocab.value_ids(), risk_ids=cand,
                             support_ids=[p["incident_id"] for p in members],
                             limits={"elements": cfg["profile"]["max_elements"]})
        yield g, members, parent, system, user, schema


def run_motifs(cfg: Config, provider: Provider, vocab: Vocab, limit: int | None = None, log=print) -> dict:
    scfg = stage_cfg(cfg, "abstract")
    cache, psha, out = Cache(cfg.path("cache_dir")), prompt_sha(cfg), Path(cfg.path("output_dir"))
    rows, logs, stats, done = [], [], defaultdict(int), {}
    invalid = out_file(cfg, "invalid_motifs.jsonl")
    invalid.unlink(missing_ok=True)
    held, risks = test_ids(cfg), load_risks(cfg)
    train = [p for p in read_jsonl(out_file(cfg, "profiles.jsonl")) if p["incident_id"] not in held]
    def one(item):
        g, members, parent, system, user, schema = item
        lc = level_check(g, parent, vocab, risks_per_system(cfg) > 1)
        mc = match_check(cfg, vocab, g, members, train, risks)
        extra = lambda d: lc(d) or mc(d)
        return call(scfg, provider, cache, system, user, schema,
                    lambda d: check_structure(d, vocab, "manifests_at") +
                    ([] if d["manifests_at"] else ["manifests_at is empty"]) + extra(d),
                    g["motif_id"], log, invalid, normalise=lambda d: drop_superclasses(d, vocab))

    workers = max(1, int(cfg.get("abstract_concurrency") or 1))
    if workers == 1:  # parents first, as before
        done_items = ((item, one(item)) for item in plan_motifs(cfg, vocab, limit, done))
    else:
        done_items = _parallel_levels(cfg, vocab, limit, done, one, workers)
    for (g, members, parent, system, user, schema), (data, entry, lrow) in done_items:
        logs.append(lrow)
        stats["cached" if lrow["answer_source"] == "cache" else "called"] += lrow["status"] == "ok"
        if data is None:
            stats["skipped"] += 1
            continue
        row = {"motif_key": g["motif_id"], "motif_hash": g["motif_hash"], "level": level_of(g.get("motif_level")),
               "context": g.get("shared_context", ""),
               "parent_key": g.get("architectural_motif_id") or g.get("general_motif_id", ""),
               "group_risk_id": g["top_risk"], "group_element_classes": g["architecture_classes"],
               "group_incident_ids": g["incidents"].split(),
               "answer": data, "model": scfg["model"], "model_version": entry.get("model_version", ""),
               "prompt_sha256": psha, "run_date": entry.get("run_date", ""), "settings": entry.get("settings", {})}
        rows.append(row)
        done[g["motif_id"]] = row
    out.mkdir(parents=True, exist_ok=True)
    (out_file(cfg, "motifs.jsonl")).write_text("".join(dumps(r) + "\n" for r in rows), encoding="utf-8")
    write_csv(out_file(cfg, "motif_log.csv"), list(logs[0].keys()) if logs else ["id"], logs)
    stats["motifs"] = len(rows)
    return dict(stats)


def _parallel_levels(cfg: Config, vocab: Vocab, limit, done: dict, one, workers: int):
    """Architectural level before application level"""
    left = limit
    for lvl in (ARCH, APP):
        items = list(plan_motifs(cfg, vocab, left, done, level=lvl))
        if left is not None:
            left -= len(items)
        with ThreadPoolExecutor(workers) as ex:  # order kept
            results = list(ex.map(one, items))
        yield from zip(items, results)  # caller fills done


# dry run and estimate
def remember_cached(scfg: Config, cache: Cache, stage: str, item: dict, system: str, user: str, schema: dict,
                    done: dict) -> bool:
    entry = cache.get(cache_key(scfg, system, user, api_schema(schema)))
    if entry is None:
        return False
    if stage == "abstract" and level_of(item.get("motif_level")) == ARCH:
        try:
            done[item["motif_id"]] = {"answer": json.loads(entry["text"])}
        except (ValueError, KeyError):
            pass
    return True


def dry_run(cfg: Config, vocab: Vocab, stage: str, limit: int | None = None) -> int:
    folder = Path(cfg.path("output_dir")) / "prompts_preview" / stage
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.md"):
        old.unlink()
    scfg, cache, done = stage_cfg(cfg, stage), Cache(cfg.path("cache_dir")), {}
    plan = plan_profiles(cfg, vocab, limit) if stage == "profile" else plan_motifs(cfg, vocab, limit, done)
    n = 0
    for t in plan:
        item, (system, user, schema) = t[0], t[-3:]
        remember_cached(scfg, cache, stage, item, system, user, schema, done)
        name = item["incident_id"] if stage == "profile" else item["motif_id"]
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
    done = {}
    plan = plan_profiles(cfg, vocab, limit) if stage == "profile" else plan_motifs(cfg, vocab, limit, done)
    calls = cached = in_tokens = 0
    for t in plan:
        item, (system, user, schema) = t[0], t[-3:]
        api = api_schema(schema)
        if remember_cached(scfg, cache, stage, item, system, user, schema, done):
            cached += 1
            continue
        calls += 1
        in_tokens += round((len(system) + len(user) + len(json.dumps(api))) / est["chars_per_token"])
    per_call = est["answer_tokens_per_call"][stage] + est["thinking_tokens_per_call"][scfg["effort"]]
    out_tokens = calls * per_call
    costs = {m: round(in_tokens / 1e6 * p["input"] + out_tokens / 1e6 * p["output"], 4) for m, p in cfg["pricing"].items()}
    return {"stage": stage, "model": scfg["model"], "effort": scfg["effort"], "calls": calls, "cached_free": cached,
            "input_tokens": in_tokens, "output_tokens_assumed": out_tokens, "output_tokens_per_call_assumed": per_call,
            "token_count_method": f"chars/{est['chars_per_token']}", "cost_usd_by_model": costs,
            "cost_usd_configured_model": costs.get(scfg["model"])}
