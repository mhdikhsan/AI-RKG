from __future__ import annotations

import hashlib
import itertools
import json
import math
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from llm_mitigation.config import Config, read_csv, write_csv
from llm_mitigation.providers import Provider, ProviderError, ProviderResult
from llm_mitigation.run import Cache, parse_answer

from . import accepted as accepted_mod
from . import review as review_mod
from .check import crosswalk_links
from .core import (Vocab, class_text, dumps, element_text, elements_text, judge_cfg, located_at, out_file,
                   slug, stage_cfg, structure_text)
from .stages import (call, incident_block, judge_prompt_sha, load_risks, read_jsonl, read_systems, render, risks_block,
                     top_risk)

SYSTEM_VERDICTS = ("supported", "not_supported", "unclear")
MOTIF_VERDICTS = ("pass", "fail", "unclear")
KINDS = ("elements", "flows", "contexts", "risks", "failure_point")
CRITERIA = {
    "C1_evidence": "Does the motif agree with the evidence systems: are its elements and flows in them, and is none "
                   "missing that they report?",
    "C2_risk_fit": "Do the incident records of the evidence report the indicated risk as the catalogue describes it?",
    "C3_necessity": "Does the motif have every element and application context the risk needs, and none it does "
                    "not need?",
    "C5_distinctness": "Is the condition different from every listed motif with the same or a mapped risk?",
    "C6_architecture_determined": "Does the risk follow from the architecture and context, not only from the intent "
                                  "of an actor?",
}
SYSTEM_JUDGEMENT_COLS = ["incident_id", "system_decision", "kind", "part_id", "part", "verdict", "rationale", "quote"]
MOTIF_JUDGEMENT_COLS = (["motif_id", "version", "name", "risk_id", "decision", "motif_validation", "C4_specificity",
                         "group_fit"] + [f"{c}{s}" for c in CRITERIA for s in ("", "_rationale", "_quote")] + ["verdicts"])


def judge_name(cfg: Config) -> str:
    return "judge-" + slug(str(stage_cfg(cfg, "judge")["model"]))


def fill_ids(schema: dict, parts: dict[str, list]) -> dict:
    s = json.loads(json.dumps(schema))
    for kind, items in parts.items():
        if items:
            s["properties"][kind]["items"]["properties"]["id"]["enum"] = [i for i, _ in items]
    return s


def system_parts(answer: dict) -> dict[str, list[tuple[str, str]]]:
    """Judged parts of one system: kind -> (id, text)"""
    el = lambda i: element_text(answer, i)
    risks = list(dict.fromkeys(r["risk_id"] for r in answer.get("risks") or []))
    return {"elements": [(e["id"], f"{class_text(e)}, called \"{e.get('label', '')}\"") for e in answer["elements"]],
            "flows": [(f"f{n}", f"{el(f['from'])} {f['relation']} {el(f['to'])}")
                      for n, f in enumerate(answer["flows"], 1)],
            "contexts": [(f"c{n}", f"{c['class']} = {c['existing']}") for n, c in enumerate(answer["contexts"], 1)],
            "risks": [(r, r) for r in risks],
            "failure_point": [("failure_point", el(answer["failure_point"]))] if answer.get("failure_point") else []}


def system_block(answer: dict, parts: dict) -> str:
    quotes = {e["id"]: (e.get("evidence") or "").strip() for e in answer["elements"]}
    titles = {"elements": "Elements", "flows": "Flows", "contexts": "Application context", "risks": "Risks",
              "failure_point": "Element where the failure shows"}
    lines = []
    for kind in KINDS:
        lines.append(f"{titles[kind]}:")
        for i, text in parts[kind]:
            q = f' (quoted by the extraction: "{quotes[i]}")' if kind == "elements" and quotes.get(i) else ""
            lines.append(f"- {i}: {text}{q}")
        if not parts[kind]:
            lines.append("- none")
    return "\n".join(lines)


def parts_check(parts: dict):
    def check(d: dict) -> list[str]:
        errors = []
        for kind in KINDS:
            want, got = [i for i, _ in parts[kind]], [x["id"] for x in d[kind]]
            if sorted(want) != sorted(got):
                errors.append(f"{kind}: judge each of {want or 'no items'} exactly once (got {got})")
        return errors
    return check


def system_decision(answer: dict, judgement: dict) -> tuple[dict | None, list[str], list[str]]:
    """Pruned answer, or None when excluded, with what was removed and what stays unclear"""
    ids = lambda v: {k: [x["id"] for x in judgement[k] if x["verdict"] == v] for k in KINDS}
    bad, unc = ids("not_supported"), ids("unclear")
    main = top_risk(answer)
    if bad["elements"] or bad["flows"] or main in bad["risks"]:
        why = [f"{k[:-1]} {i}" for k in ("elements", "flows") for i in bad[k]]
        return None, why + ([f"main risk {main}"] if main in bad["risks"] else []), []
    # unclear element, flow or main risk stays flagged
    flagged = [f"{k[:-1]} {i}" for k in ("elements", "flows") for i in unc[k]]
    flagged += [f"main risk {main}"] if main in unc["risks"] else []
    for k in ("contexts", "risks", "failure_point"):
        bad[k] += [i for i in unc[k] if i != main]
    a = json.loads(json.dumps(answer))
    drop_ctx = {int(i[1:]) - 1 for i in bad["contexts"]}
    removed = [f"context {c['class']}={c['existing']}" for n, c in enumerate(a["contexts"]) if n in drop_ctx]
    a["contexts"] = [c for n, c in enumerate(a["contexts"]) if n not in drop_ctx]
    removed += [f"risk {r}" for r in bad["risks"]]
    a["risks"] = [r for r in a.get("risks") or [] if r["risk_id"] not in bad["risks"]]
    a["risk_chain"] = [c for c in a.get("risk_chain") or [] if not {c["cause"], c["effect"]} & set(bad["risks"])]
    if bad["failure_point"]:
        removed.append(f"failure point {a['failure_point']}")
        a["failure_point"] = ""
    return a, removed, flagged


def plan_system_judgements(cfg: Config, limit: int | None = None):
    incidents = {r["incident_id"]: r for r in read_csv(cfg.path("incidents"))}
    risks = load_risks(cfg)
    base = json.loads(cfg.path("schema_judge_system").read_text(encoding="utf-8"))
    for n, p in enumerate(read_jsonl(out_file(cfg, "profiles.jsonl"))):
        if limit is not None and n >= limit:
            break
        if p["incident_id"] not in incidents:
            continue
        parts = system_parts(p["answer"])
        ids = [r for r, _ in parts["risks"] if r in risks]
        system, user = render(cfg.path("prompt_judge_system"), {
            "incident_block": incident_block(incidents[p["incident_id"]]),
            "system_block": system_block(p["answer"], parts), "risks_block": risks_block(ids, risks)})
        yield p, parts, system, user, fill_ids(base, parts)


def run_judge_systems(cfg: Config, provider: Provider, limit: int | None = None, log=print) -> dict:
    scfg, cache, psha = stage_cfg(cfg, "judge_systems"), Cache(cfg.path("cache_dir")), judge_prompt_sha(cfg)
    invalid = out_file(cfg, "invalid_system_judgements.jsonl")
    invalid.unlink(missing_ok=True)
    plan = list(plan_system_judgements(cfg, limit))
    one = lambda t: call(scfg, provider, cache, t[2], t[3], t[4], parts_check(t[1]), t[0]["incident_id"], log, invalid)
    with ThreadPoolExecutor(max(1, int(cfg.get("concurrency") or 1))) as ex:
        results = list(ex.map(one, plan))
    judgements, kept, rows, logs, stats = [], [], [], [], Counter()
    for (p, parts, *_), (data, entry, lrow) in zip(plan, results):
        logs.append(lrow)
        if data is None:
            stats["not_judged"] += 1
            continue
        answer, removed, flagged = system_decision(p["answer"], data)
        decision = "excluded" if answer is None else "kept"
        stats[decision] += 1
        stats["parts_removed"] += len(removed) if answer is not None else 0
        stats["kept_with_unclear"] += bool(flagged)
        text = {k: dict(v) for k, v in parts.items()}
        for kind in KINDS:
            for x in data[kind]:
                stats[x["verdict"]] += 1
                rows.append({"incident_id": p["incident_id"], "system_decision": decision, "kind": kind,
                             "part_id": x["id"], "part": text[kind][x["id"]], "verdict": x["verdict"],
                             "rationale": x["rationale"], "quote": x["quote"]})
        judgements.append({"incident_id": p["incident_id"], "answer": data, "decision": decision, "removed": removed,
                           "unclear": flagged, "model": scfg["model"], "model_version": entry.get("model_version", ""),
                           "prompt_sha256": psha, "run_date": entry.get("run_date", ""),
                           "settings": entry.get("settings", {})})
        if answer is not None:
            kept.append({**p, "answer": answer, "judge": {"model": scfg["model"], "removed": removed,
                                                             "unclear": flagged}})
    out_file(cfg, "system_judgements.jsonl").write_text("".join(dumps(r) + "\n" for r in judgements), encoding="utf-8")
    out_file(cfg, "judged_systems.jsonl").write_text("".join(dumps(r) + "\n" for r in kept), encoding="utf-8")
    write_csv(out_file(cfg, "system_judgements.csv"), SYSTEM_JUDGEMENT_COLS, rows)
    write_csv(out_file(cfg, "system_judge_log.csv"), list(logs[0].keys()) if logs else ["id"], logs)
    return {"systems": len(plan), **dict(stats)}


def similar_motifs(cfg: Config, vocab: Vocab, m: dict, others: list[dict], limit: int = 10) -> list[dict]:
    """Motifs with the same or a mapped risk"""
    links, risk = crosswalk_links(cfg), m["answer"]["risk_id"]
    hits = [o for o in others if o["motif_key"] != m["motif_key"]
            and (o["answer"]["risk_id"] == risk or frozenset((o["answer"]["risk_id"], risk)) in links)]
    return sorted(hits, key=lambda o: (o["answer"]["risk_id"] != risk, o["motif_key"]))[:limit]


def motif_text(m: dict) -> str:
    a = m["answer"]
    ctx = "; ".join(f"{c['class']}={c['existing']}" for c in a["contexts"]) or "none"
    return (f"- id: {m['motif_key']}\n  name: {a['name']}\n  risk: {a['risk_id']}\n"
            f"  architecture: {structure_text(a, mark=False)}\n  required application context: {ctx}\n"
            f"  risk manifests at: {elements_text(a, located_at(a))}")


def evidence_block(systems: list[dict], incidents: dict, max_chars: int = 1200) -> str:
    out = []
    for p in systems:
        a, inc = p["answer"], incidents.get(p["incident_id"], {})
        text = " ".join((inc.get("description") or "").split())
        quotes = "; ".join(f"{e['id']} \"{e['evidence'].strip()}\"" for e in a["elements"] if (e.get("evidence") or "").strip())
        out.append(f"- incident: {p['incident_id']}\n  title: {p.get('title', '')}\n"
                   f"  record: {text[:max_chars]}{'...' if len(text) > max_chars else ''}\n"
                   f"  architecture: {structure_text(a, mark=False)}\n"
                   f"  application context: " + ("; ".join(f"{c['class']}={c['existing']}" for c in a["contexts"]) or "none")
                   + "\n  risks: " + ("; ".join(r["risk_id"] for r in a.get("risks") or []) or "none")
                   + f"\n  quotes: {quotes or 'none'}")
    return "\n".join(out) or "(none)"


def shown_evidence(cfg: Config, a: dict, systems: dict) -> list[dict]:
    """The evidence the judge and the audit both see"""
    return [systems[s] for s in a["support"] if s in systems][:int(judge_cfg(cfg)["max_evidence_systems"])]


def numbers_text(c: dict) -> str:
    return (f"matches {c.get('matches_training_systems', '?')} training systems (share {c.get('match_share', '?')}); "
            f"matches {c.get('matches_shown_systems', '?')} of the systems it was written from")


def motif_decision(verdicts: dict, validation: str) -> str:
    vals = [verdicts[c]["verdict"] for c in CRITERIA]
    if validation == "fail" or "fail" in vals:
        return "reject"
    return "unclear" if "unclear" in vals else "accept"


def motif_rank(key: str, check: dict) -> tuple:
    """Stronger first: motif validation passed, more matching systems"""
    hits = (check.get("matches_training_systems") or "0").split()[0]
    return (check.get("motif_validation") != "pass", -int(hits) if hits.isdigit() else 0, key)


def resolve_distinctness(items: list[tuple[str, dict, dict]]) -> dict:
    """C5 fails only against an accepted motif or a stronger candidate that is kept"""
    out, keys = {}, {t[0] for t in items}
    for key, check, data in sorted(items, key=lambda t: motif_rank(t[0], t[1])):
        data, note = json.loads(json.dumps(data)), ""
        c5 = data["C5_distinctness"]
        other = (c5.get("same_as") or "").strip()
        if c5["verdict"] == "fail" and other in keys:
            if other not in out:
                note = f"C5 not counted: {other} is the weaker motif"
            elif out[other][0] == "reject":
                note = f"C5 not counted: {other} was rejected"
            if note:
                c5["verdict"] = "pass"
        out[key] = (motif_decision(data, check.get("motif_validation", "")), data, note)
    return out


def plan_motif_judgements(cfg: Config, vocab: Vocab, limit: int | None = None):
    path = out_file(cfg, "check.csv")
    if not path.exists():
        raise SystemExit("judge-motifs: run `llm-motif check` first (motif validation numbers)")
    checks = {r["motif_id"]: r for r in read_csv(path)}
    incidents = {r["incident_id"]: r for r in read_csv(cfg.path("incidents"))}
    systems = {p["incident_id"]: p for p in read_systems(cfg)}
    risks = load_risks(cfg)
    motifs = [m for m in read_jsonl(out_file(cfg, "motifs.jsonl")) if m["motif_key"] in checks]
    keys = {m["motif_key"] for m in motifs}
    accepted = [m for m in accepted_mod.load(cfg, vocab, {}) if not m["deprecated"] and m["motif_key"] not in keys]
    schema = json.loads(cfg.path("schema_judge_motif").read_text(encoding="utf-8"))
    for n, m in enumerate(motifs):
        if limit is not None and n >= limit:
            break
        a = m["answer"]
        sim = similar_motifs(cfg, vocab, m, motifs + accepted)
        rid = [a["risk_id"]] if a["risk_id"] in risks else []
        system, user = render(cfg.path("prompt_judge_motif"), {
            "motif_block": motif_text(m) + f"\n  description: {a['description']}",
            "risks_block": risks_block(rid, risks, max_desc=1200),
            "evidence_block": evidence_block(shown_evidence(cfg, a, systems), incidents),
            "numbers_block": numbers_text(checks[m["motif_key"]]),
            "similar_block": "\n".join(motif_text(o) for o in sim) or "(none)"})
        yield m, checks[m["motif_key"]], system, user, schema


def run_judge_motifs(cfg: Config, provider: Provider, vocab: Vocab, limit: int | None = None, log=print) -> dict:
    scfg, cache, psha = stage_cfg(cfg, "judge"), Cache(cfg.path("cache_dir")), judge_prompt_sha(cfg)
    invalid = out_file(cfg, "invalid_motif_judgements.jsonl")
    invalid.unlink(missing_ok=True)
    plan = list(plan_motif_judgements(cfg, vocab, limit))
    one = lambda t: call(scfg, provider, cache, t[2], t[3], t[4], lambda d: [], t[0]["motif_key"], log, invalid)
    with ThreadPoolExecutor(max(1, int(cfg.get("abstract_concurrency") or 1))) as ex:
        results = list(ex.map(one, plan))
    judgements, rows, logs, decisions, stats = [], [], [], {}, Counter()
    final = resolve_distinctness([(m["motif_key"], c, d) for (m, c, *_), (d, _, _) in zip(plan, results) if d is not None])
    for (m, c, *_), (raw, entry, lrow) in zip(plan, results):
        logs.append(lrow)
        if raw is None:
            stats["not_judged"] += 1
            continue
        a, ver = m["answer"], accepted_mod.motif_version(m["answer"])
        decision, data, c5_note = final[m["motif_key"]]
        stats[decision] += 1
        stats["c5_not_counted"] += bool(c5_note)
        c4 = "fail" if c.get("too_generic") == "yes" else "pass"
        fit = "fail" if c.get("fits_group") == "no" else "pass"
        failed = [k for k in CRITERIA if data[k]["verdict"] == "fail"] + (["C4_specificity"] if c4 == "fail" else []) \
            + (["group_fit"] if fit == "fail" else [])
        text = " | ".join([f"{k}: {data[k]['verdict']}. {data[k]['rationale']}" for k in CRITERIA]
                          + [f"C4_specificity: {c4} (match share {c.get('match_share', '?')})",
                             f"group_fit: {fit} (matches {c.get('matches_shown_systems', '?')} shown systems)"]
                          + ([c5_note] if c5_note else []))
        row = {"motif_id": m["motif_key"], "version": ver, "name": a["name"], "risk_id": a["risk_id"],
               "decision": decision, "motif_validation": c.get("motif_validation", ""), "C4_specificity": c4,
               "group_fit": fit, "verdicts": text}
        for k in CRITERIA:
            row.update({k: data[k]["verdict"], f"{k}_rationale": data[k]["rationale"], f"{k}_quote": data[k]["quote"]})
        rows.append(row)
        judgements.append({"motif_id": m["motif_key"], "version": ver, "answer": data, "judge_answer": raw,
                           "c5_note": c5_note, "decision": decision,
                           "C4_specificity": c4, "group_fit": fit, "model": scfg["model"],
                           "model_version": entry.get("model_version", ""), "prompt_sha256": psha,
                           "run_date": entry.get("run_date", ""), "settings": entry.get("settings", {})})
        if decision != "unclear":  # unclear waits for a person
            note = "all criteria pass" if decision == "accept" else "failed: " + ", ".join(failed)
            decisions[(m["motif_key"], ver)] = (decision, note)
    out_file(cfg, "motif_judgements.jsonl").write_text("".join(dumps(r) + "\n" for r in judgements), encoding="utf-8")
    write_csv(out_file(cfg, "motif_judgements.csv"), MOTIF_JUDGEMENT_COLS, rows)
    write_csv(out_file(cfg, "motif_judge_log.csv"), list(logs[0].keys()) if logs else ["id"], logs)
    sheet = review_mod.export(cfg, force=True, reviewer=judge_name(cfg), vocab=vocab, role="judge", decisions=decisions)
    return {"candidates": len(plan), **dict(stats), "judge_sheet": str(sheet)}


SYSTEM_AUDIT_COLS = ["incident_id", "title", "url", "incident_text", "kind", "part_id", "part", "extraction_quote",
                     "reviewer", "verdict", "note"]
MOTIF_AUDIT_COLS = ["motif_id", "version", "name", "description", "risk", "architecture", "required_contexts",
                    "risk_manifests_at", "evidence", "evidence_urls", "match_numbers", "similar_motifs", "criterion", "question",
                    "reviewer", "verdict", "note"]


def _order(seed: str, ids) -> list[str]:
    return sorted(ids, key=lambda i: hashlib.sha256(f"{seed}|{i}".encode("utf-8")).hexdigest())


def sample_systems(cfg: Config) -> list[str]:
    jc = judge_cfg(cfg)
    """Half from systems with an unclear part, half from the rest"""
    js = list(read_jsonl(out_file(cfg, "system_judgements.jsonl")))
    has = lambda j: any(x["verdict"] == "unclear" for k in KINDS for x in j["answer"][k])
    unc = _order(jc["audit_seed"], [j["incident_id"] for j in js if has(j)])
    rest = _order(jc["audit_seed"], [j["incident_id"] for j in js if not has(j)])
    n = min(len(js), int(jc["system_audit_count"]))
    take_u = min(len(unc), max(n // 2, n - len(rest)))
    return sorted(unc[:take_u] + rest[: n - take_u])


def sample_motifs(cfg: Config) -> list[tuple[str, str]]:
    """Half accepted, half rejected by the judge"""
    jc = judge_cfg(cfg)
    js = [j for j in read_jsonl(out_file(cfg, "motif_judgements.jsonl")) if j["decision"] != "unclear"]
    total = len(js)
    n = total if total <= int(jc["motif_audit_all_up_to"]) else \
        min(total, max(int(jc["motif_audit_min"]), math.ceil(total * float(jc["motif_audit_fraction"]))))
    key = {f"{j['motif_id']} {j['version']}": j for j in js}
    acc = _order(jc["audit_seed"], [k for k, j in key.items() if j["decision"] == "accept"])
    rej = _order(jc["audit_seed"], [k for k, j in key.items() if j["decision"] == "reject"])
    take_a = min(len(acc), max(n // 2, n - len(rej)))
    picked = acc[:take_a] + rej[: n - take_a]
    return sorted(tuple(k.split(" ", 1)) for k in picked)


def system_audit_rows(cfg: Config, ids: list[str], reviewer: str) -> list[dict]:
    incidents = {r["incident_id"]: r for r in read_csv(cfg.path("incidents"))}
    systems = {p["incident_id"]: p for p in read_jsonl(out_file(cfg, "profiles.jsonl"))}
    rows = []
    for iid in ids:
        p, inc = systems[iid], incidents.get(iid, {})
        quotes = {e["id"]: (e.get("evidence") or "").strip() for e in p["answer"]["elements"]}
        first = True
        for kind, items in system_parts(p["answer"]).items():
            for i, text in items:
                rows.append({"incident_id": iid, "title": p.get("title", ""), "url": p.get("url", ""),
                             "incident_text": incident_block(inc) if first and inc else "", "kind": kind, "part_id": i,
                             "part": text, "extraction_quote": quotes.get(i, ""), "reviewer": reviewer,
                             "verdict": "", "note": ""})
                first = False
    return rows


def motif_audit_rows(cfg: Config, vocab: Vocab, picked: list[tuple[str, str]], reviewer: str) -> list[dict]:
    motifs = {(m["motif_key"], accepted_mod.motif_version(m["answer"])): m for m in read_jsonl(out_file(cfg, "motifs.jsonl"))}
    checks = {r["motif_id"]: r for r in read_csv(out_file(cfg, "check.csv"))}
    systems = {p["incident_id"]: p for p in read_systems(cfg)}
    incidents = {r["incident_id"]: r for r in read_csv(cfg.path("incidents"))}
    others = list(motifs.values()) + [m for m in accepted_mod.load(cfg, vocab, {}) if not m["deprecated"]]
    risks = load_risks(cfg)
    rows = []
    for key in picked:
        m = motifs.get(key)
        if m is None:
            continue
        a, risk = m["answer"], risks.get(m["answer"]["risk_id"], {})
        sim = similar_motifs(cfg, vocab, m, others)
        shown = shown_evidence(cfg, a, systems)
        info = {"name": a["name"], "description": a["description"],
                "risk": f"{a['risk_id']}: {risk.get('name', '')}. {(risk.get('description') or '').strip()}",
                "architecture": structure_text(a),
                "required_contexts": "; ".join(f"{c['class']}={c['existing']}" for c in a["contexts"]) or "none",
                "risk_manifests_at": elements_text(a, located_at(a)),
                "evidence": evidence_block(shown, incidents),
                "evidence_urls": " | ".join(f"{p['incident_id']} {p.get('url', '')}".strip() for p in shown),
                "match_numbers": numbers_text(checks.get(key[0], {})),
                "similar_motifs": "\n".join(motif_text(o) for o in sim) or "(none)"}
        for n, (crit, question) in enumerate(CRITERIA.items()):
            rows.append({"motif_id": key[0], "version": key[1], **(info if n == 0 else {}), "criterion": crit,
                         "question": question, "reviewer": reviewer, "verdict": "", "note": ""})
    return rows


def audit_sample(cfg: Config, what: str, reviewers: list[str], vocab: Vocab | None = None) -> dict:
    """Blind sheets: the judge verdict is not shown"""
    if what == "systems":
        ids = sample_systems(cfg)
        write_csv(out_file(cfg, "audit_systems_sample.csv"), ["incident_id"], [{"incident_id": i} for i in ids])
        make, cols, n = (lambda r: system_audit_rows(cfg, ids, r)), SYSTEM_AUDIT_COLS, len(ids)
    else:
        picked = sample_motifs(cfg)
        write_csv(out_file(cfg, "audit_motifs_sample.csv"), ["motif_id", "version"],
                  [{"motif_id": a, "version": b} for a, b in picked])
        vocab = vocab or Vocab()
        make, cols, n = (lambda r: motif_audit_rows(cfg, vocab, picked, r)), MOTIF_AUDIT_COLS, len(picked)
    sheets = []
    for r in reviewers:
        path = out_file(cfg, f"audit_sheet_{what}_{slug(r)}.csv")
        if path.exists() and any((x.get("verdict") or "").strip() for x in read_csv(path)):
            raise SystemExit(f"{path} already holds verdicts; move it away first")
        write_csv(path, cols, make(r))
        sheets.append(str(path))
    return {"what": what, "sampled": n, "sheets": sheets}


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
    return 1.0 if pe == 1 else round((po - pe) / (1 - pe), 4)


def judge_verdicts(cfg: Config, what: str) -> dict[tuple, str]:
    out = {}
    if what == "systems":
        for j in read_jsonl(out_file(cfg, "system_judgements.jsonl")):
            for kind in KINDS:
                for x in j["answer"][kind]:
                    out[(j["incident_id"], kind, x["id"])] = x["verdict"]
    else:
        for j in read_jsonl(out_file(cfg, "motif_judgements.jsonl")):
            raw = j.get("judge_answer") or j["answer"]
            for c in CRITERIA:
                out[(f"{j['motif_id']} {j['version']}", "criterion", c)] = raw[c]["verdict"]
    return out


def read_audit(what: str, paths: list[Path]) -> tuple[dict[str, dict[tuple, str]], list[str]]:
    valid = SYSTEM_VERDICTS if what == "systems" else MOTIF_VERDICTS
    out, errors = defaultdict(dict), []
    for path in paths:
        for n, r in enumerate(read_csv(Path(path)), start=2):
            v, who = (r.get("verdict") or "").strip().lower(), (r.get("reviewer") or "").strip()
            if not v:
                continue
            if v not in valid or not who:
                errors.append(f"{Path(path).name} row {n}: verdict {v!r} needs a reviewer and one of {', '.join(valid)}")
                continue
            key = (r["incident_id"], r["kind"], r["part_id"]) if what == "systems" else \
                (f"{r['motif_id']} {r['version']}", "criterion", r["criterion"])
            out[who][key] = v
    return out, errors


def audit_compare(cfg: Config, what: str, paths: list[Path]) -> dict:
    people, errors = read_audit(what, paths)
    if errors:
        raise SystemExit("audit-compare: sheets have errors:\n  " + "\n  ".join(errors))
    raters = {**people, "judge": judge_verdicts(cfg, what)}
    good = "supported" if what == "systems" else "pass"
    group = (lambda k: k[1]) if what == "systems" else (lambda k: k[2])
    share = {}
    for who, votes in people.items():
        per = defaultdict(list)
        for k, v in votes.items():
            per[group(k)].append(v == good)
        share[who] = {g: {"n": len(x), f"share_{good}": round(sum(x) / len(x), 4)} for g, x in sorted(per.items())}
    agreement = {}
    for a, b in itertools.combinations(sorted(raters), 2):
        keys = sorted(set(raters[a]) & set(raters[b]))
        pairs = [(raters[a][k], raters[b][k]) for k in keys]
        per = defaultdict(list)
        for k in keys:
            per[group(k)].append((raters[a][k], raters[b][k]))
        agreement[f"{a} vs {b}"] = {
            "n": len(pairs), "agreement": round(sum(x == y for x, y in pairs) / len(pairs), 4) if pairs else None,
            "cohen_kappa": cohen_kappa(pairs),
            "by_part": {g: {"n": len(x), "cohen_kappa": cohen_kappa(x)} for g, x in sorted(per.items())}}
    rated = sorted(set().union(*(set(v) for v in people.values()))) if people else []
    names = sorted(raters)
    rows = []
    for k in rated:
        votes = {w: raters[w].get(k, "") for w in names}
        if len({v for v in votes.values() if v}) > 1:
            rows.append({"item": k[0], "kind": k[1], "part": k[2], **votes})
    write_csv(out_file(cfg, f"audit_{what}_disagreements.csv"), ["item", "kind", "part"] + names, rows)
    summary = {"what": what, "reviewers": sorted(people), "rated_parts": len(rated), "share_by_reviewer": share,
               "agreement": agreement, "disagreements": len(rows)}
    out_file(cfg, f"audit_{what}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def agent_dir(cfg: Config) -> Path:
    return out_file(cfg, "system_judgements.jsonl").parent / "agent"


def prompt_key(user: str) -> str:
    return hashlib.sha256(user.encode("utf-8")).hexdigest()


class AnswersProvider(Provider):
    """Reads the answers collected under output/judge/agent/answers"""
    name = "answers"

    def __init__(self, cfg: Config):
        self.cfg, self.answers, self.models = cfg, {}, {}
        folder = agent_dir(cfg) / "answers"
        named = folder / "models.json"
        by_batch = json.loads(named.read_text(encoding="utf-8-sig")) if named.exists() else {}
        for f in sorted(folder.glob("*.jsonl")):
            for r in read_jsonl(f):
                self.answers[r["prompt_sha256"]] = r["answer"]
                self.models[r["prompt_sha256"]] = by_batch.get(f.stem, str(cfg["model"]))

    def with_cfg(self, cfg: Config) -> "AnswersProvider":
        return self

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult:
        answer = self.answers.get(prompt_key(user))
        if answer is None:
            raise ProviderError("no answer from the agent")
        return ProviderResult(text=json.dumps(answer, ensure_ascii=False),
                              model_version=self.models[prompt_key(user)], stop_reason="end_turn")


def agent_plan(cfg: Config, what: str, vocab: Vocab | None = None):
    """id, system prompt, user prompt, schema, check"""
    if what == "systems":
        for p, parts, system, user, schema in plan_system_judgements(cfg):
            yield p["incident_id"], system, user, schema, parts_check(parts)
    else:
        for m, _, system, user, schema in plan_motif_judgements(cfg, vocab or Vocab()):
            yield m["motif_key"], system, user, schema, (lambda d: [])


def export_prompts(cfg: Config, what: str, batch_size: int = 30, vocab: Vocab | None = None) -> dict:
    """Batches of prompts not answered yet"""
    folder = agent_dir(cfg)
    done = set(AnswersProvider(cfg).answers)
    sent = {i for f in (folder / "in").glob(f"{what}_*.ids.json") for i in json.loads(f.read_text(encoding="utf-8"))}
    todo, system = [], ""
    for i, system, user, *_ in agent_plan(cfg, what, vocab):
        if prompt_key(user) not in done and i not in sent:
            todo.append((i, user))
    (folder / "in").mkdir(parents=True, exist_ok=True)
    (folder / "out").mkdir(parents=True, exist_ok=True)
    if system:
        (folder / f"instructions_{what}.md").write_text(system, encoding="utf-8")
    start = len(list((folder / "in").glob(f"{what}_*.md")))
    names = []
    for n in range(0, len(todo), batch_size):
        name = f"{what}_{start + n // batch_size + 1:03d}"
        chunk = todo[n:n + batch_size]
        (folder / "in" / f"{name}.md").write_text(
            "\n\n".join(f"===== ITEM {i} =====\n\n{user}" for i, user in chunk), encoding="utf-8")
        (folder / "in" / f"{name}.ids.json").write_text(json.dumps([i for i, _ in chunk]), encoding="utf-8")
        names.append(name)
    return {"what": what, "items": len(todo), "batches": names}


def collect_answers(cfg: Config, what: str, path: Path, vocab: Vocab | None = None) -> dict:
    """Checks one answer file of an agent and keeps the valid answers"""
    path = Path(path)
    try:
        given = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return {"file": path.name, "valid": 0, "errors": {"file": f"invalid JSON: {e}"}}
    want = json.loads((agent_dir(cfg) / "in" / f"{path.stem}.ids.json").read_text(encoding="utf-8"))
    plan = {i: (user, schema, check) for i, _, user, schema, check in agent_plan(cfg, what, vocab) if i in want}
    rows, errors = [], {}
    for i in want:
        if i not in given:
            errors[i] = "missing"
            continue
        user, schema, check = plan[i]
        try:
            data = parse_answer(json.dumps(given[i]), schema)
            problems = check(data)
            if problems:
                raise ValueError("; ".join(problems))
        except ValueError as e:
            errors[i] = str(e)[:300]
            continue
        rows.append({"id": i, "prompt_sha256": prompt_key(user), "answer": data})
    out = agent_dir(cfg) / "answers" / f"{path.stem}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(dumps(r) + "\n" for r in rows), encoding="utf-8")
    return {"file": path.name, "valid": len(rows), "errors": errors}
