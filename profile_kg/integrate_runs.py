"""Integrate three profile runs into one dataset (design: docs/profile_integration.md).

Per incident: tier A (>= 2 answers with the same lifted workflow), B (>= 2 with the same skeleton: no markers,
no agents) or C (no agreement). A and B: the representative is the candidate most similar to all answers.
B and C: a Sonnet judge (Claude Code CLI) picks, among all answers, the one that best fits the text. Risks, contexts and stakeholders
are voted (majority of the incident's answers). The judge also runs on a seeded sample of tier B incidents as a
spot check, without changing the data.

Usage (repo root):
    .venv/bin/python -I docs/experiments/integrate_runs.py [--dry-run] [--no-judge] [--spot=20]
--dry-run prints tier counts and the first judge prompt, without calls. --no-judge uses the medoid for tier C.
"""
import collections
import csv
import hashlib
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import yaml  # noqa: E402
from llm_mitigation.env import load_env  # noqa: E402
from llm_mitigation.providers import get_provider  # noqa: E402
from llm_mitigation.run import Cache  # noqa: E402
from llm_motif.core import Vocab, load_cfg, stage_cfg, structure_text  # noqa: E402
from grouping.graph_pattern import canon, merge_twins, profile_graph  # noqa: E402
from grouping.signature import Signer  # noqa: E402
from llm_motif.stages import call, incident_block  # noqa: E402

M = ROOT / "profile_kg/llm_motif"
RUNS = {1: M / "output_prompt_v2", 2: M / "output_prompt_v2_r2", 3: M / "output_prompt_v2_r3"}
OUT = M / "output_prompt_v2_integrated/profiles"
JUDGE_CONFIG = M / "config_prompt_v2_cc.yaml"
JUDGE_CACHE = M / "cache_integration_judge"
JUDGE_MODEL = "claude-sonnet-5-5"
DRY, NO_JUDGE = "--dry-run" in sys.argv, "--no-judge" in sys.argv
JUDGED_TIERS = ("B", "C")  # tiers whose representative the judge picks (decision 2026-12-17: B too, after the spot check)
SPOT = int(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--spot=")), 20))

# ---------------------------------------------------------------- load
def jsonl(p: Path) -> list[dict]:
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]

profiles = {r: {p["incident_id"]: p for p in jsonl(d / "profiles/profiles.jsonl")} for r, d in RUNS.items()}
raws = {r: {p["incident_id"]: p for p in jsonl(d / "profiles/raw_profiles.jsonl")} for r, d in RUNS.items()}
incidents = {r["incident_id"]: r for r in csv.DictReader((ROOT / "staging/incidents/incidents.csv").open(encoding="utf-8"))}
all_ids = sorted(set().union(*profiles.values()) | set(incidents))
sig_cfg = yaml.safe_load((M / "config_prompt_v2.yaml").read_text())["group"].get("signature")
signer = Signer(Vocab(), sig_cfg)

# ---------------------------------------------------------------- signatures and similarity
def graph(answer: dict):
    return merge_twins(profile_graph(signer, answer))


def workflow_sig(g) -> str:
    return canon(g.labels, g.edges) if g.labels else "EMPTY"


def skeleton_sig(g) -> str:
    keep = [i for i, lab in enumerate(g.labels) if not lab.startswith("Agent")]
    idx = {o: n for n, o in enumerate(keep)}
    labels = [re.sub(r"\[.*?\]", "", g.labels[i]) for i in keep]
    edges = {(idx[a], rel, idx[b]) for a, rel, b in g.edges if a in idx and b in idx}
    return canon(labels, edges) if labels else "EMPTY"


def features(g) -> collections.Counter:
    c = collections.Counter(("n", lab) for lab in g.labels)
    c.update(("e", g.labels[a], rel, g.labels[b]) for a, rel, b in g.edges)
    return c


def similarity(f1: collections.Counter, f2: collections.Counter) -> float:
    union = sum((f1 | f2).values())
    return sum((f1 & f2).values()) / union if union else 1.0


def evidence_share(p: dict) -> float:
    return (p.get("evidence_found") or 0) / (p.get("evidence_total") or 1)


def medoid(cands: list[int], answers: dict[int, dict], feats: dict[int, collections.Counter]) -> int:
    score = lambda r: (sum(similarity(feats[r], feats[o]) for o in answers if o != r), evidence_share(answers[r]), -r)
    return max(cands, key=score)

# ---------------------------------------------------------------- tiers
plan, missing = {}, []
for iid in all_ids:
    answers = {r: profiles[r][iid] for r in RUNS if iid in profiles[r]}
    if not answers:
        missing.append(iid)
        continue
    graphs = {r: graph(p["answer"]) for r, p in answers.items()}
    feats = {r: features(g) for r, g in graphs.items()}
    wf = {r: workflow_sig(g) for r, g in graphs.items()}
    sk = {r: skeleton_sig(g) for r, g in graphs.items()}
    wf_groups = collections.Counter(wf.values())
    sk_groups = collections.Counter(sk.values())
    if len(answers) == 1:
        tier, cands = "single", list(answers)
    elif wf_groups.most_common(1)[0][1] >= 2:
        top = wf_groups.most_common(1)[0][0]
        tier, cands = "A", [r for r in answers if wf[r] == top]
    elif sk_groups.most_common(1)[0][1] >= 2:
        top = sk_groups.most_common(1)[0][0]
        tier, cands = "B", [r for r in answers if sk[r] == top]
    else:
        tier, cands = "C", list(answers)
    plan[iid] = {"answers": answers, "feats": feats, "tier": tier, "cands": cands,
                 "rule_choice": medoid(cands, answers, feats),
                 "workflow_votes": max(wf_groups.values()), "skeleton_votes": max(sk_groups.values())}

tiers = collections.Counter(x["tier"] for x in plan.values())
print(f"incidents with answers {len(plan)}; tiers {dict(sorted(tiers.items()))}; no answer: {missing[:10]}"
      f"{' ...' if len(missing) > 10 else ''} ({len(missing)})")

# ---------------------------------------------------------------- Sonnet judge
JUDGE_SYSTEM = """You compare alternative descriptions of the same AI incident's workflow and pick the one that best fits the incident text.

Each description lists the workflow's elements (data, models, processes, agents), with the class chosen for each element, its markers (extra classes such as personal data or generative model) and the evidence quoted from the text, then the processes with their inputs, outputs and agents, and the element where the failure occurred.

Pick the description that:
1. is supported by the text in every element and flow: an element the text does not mention or clearly imply is a serious fault;
2. includes the elements the text does name as part of the AI system's workflow: missing one is a fault, but a smaller one than inventing one;
3. uses process types that fit what each process does (training, inference, generation, transformation);
4. has only markers the text justifies (for example personal data only when the data is about identifiable people);
5. places the failure where the text says the failure happened.

Judge the workflow only; risks are not shown and are decided separately. If two descriptions are equally good, pick the simpler one. Answer with the letter of your choice and a rationale of at most three sentences naming the decisive differences."""

JUDGE_USER = """Incident text:
{incident}

{options}"""

JUDGE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["choice", "rationale"],
                "properties": {"choice": {"type": "string", "enum": ["A", "B", "C"]},
                               "rationale": {"type": "string", "maxLength": 700}}}


def describe(answer: dict) -> str:
    lines = ["Elements:"]
    for e in answer.get("elements", []):
        cls = " + ".join([e["class"], *e.get("extra_classes", [])])
        lines.append(f'- {e["id"]} {e["label"]} ({cls}); evidence: "{e.get("evidence", "")}"')
    lines.append("Workflow: " + structure_text(answer, mark=False))
    fp = answer.get("failure_point") or ""
    if fp:
        lines.append(f"Failure at: {fp}. {answer.get('failure_point_rationale', '')}")
    return "\n".join(lines)


def judge_prompt(iid: str, x: dict) -> tuple[str, dict[str, int]]:
    runs = sorted(x["answers"])
    random.Random(hashlib.sha256(iid.encode()).hexdigest()).shuffle(runs)
    letters = dict(zip("ABC", runs))
    opts = "\n\n".join(f"Description {k}:\n{describe(x['answers'][r]['answer'])}" for k, r in letters.items())
    return JUDGE_USER.format(incident=incident_block(incidents[iid]), options=opts), letters


spot_ids = sorted((i for i, x in plan.items() if x["tier"] == "B"),
                  key=lambda i: hashlib.sha256(f"spot-{i}".encode()).hexdigest())[:SPOT]
spot_ids = [i for i in spot_ids if plan[i]["tier"] not in JUDGED_TIERS]
judge_ids = [i for i, x in plan.items() if x["tier"] in JUDGED_TIERS] + spot_ids
print(f"judge calls planned: {len(judge_ids)} (tiers {', '.join(JUDGED_TIERS)}: "
      f"{sum(tiers[t] for t in JUDGED_TIERS)}; tier B spot check {len(spot_ids)})")
if DRY:
    if judge_ids:
        u, letters = judge_prompt(judge_ids[0], plan[judge_ids[0]])
        print(f"---- system ----\n{JUDGE_SYSTEM}\n---- user ({judge_ids[0]}, letters {letters}) ----\n{u}")
    sys.exit()

judged, judge_rows, raw_judge = {}, [], []
if not NO_JUDGE and judge_ids:
    load_env()
    jcfg = load_cfg(JUDGE_CONFIG)
    scfg = stage_cfg(jcfg, "profile")
    scfg["model"], scfg["effort"], scfg["max_tokens"] = JUDGE_MODEL, "medium", 8000
    provider, cache = get_provider(scfg), Cache(JUDGE_CACHE)

    def one(iid):
        user, letters = judge_prompt(iid, plan[iid])
        check = lambda d: [] if d["choice"] in letters else [f"choice {d['choice']} not offered ({list(letters)})"]
        return iid, letters, call(scfg, provider, cache, JUDGE_SYSTEM, user, JUDGE_SCHEMA, check, f"judge/{iid}")

    with ThreadPoolExecutor(int(jcfg.get("concurrency") or 4)) as ex:
        for iid, letters, (data, entry, log) in ex.map(one, judge_ids):
            run = letters.get((data or {}).get("choice", "")) if data else None
            x = plan[iid]
            judge_rows.append({"incident_id": iid, "tier": x["tier"], "purpose": "decide" if x["tier"] in JUDGED_TIERS else "spot check",
                               "letters": " ".join(f"{k}=run{r}" for k, r in letters.items()),
                               "choice": (data or {}).get("choice", ""), "chosen_run": run or "",
                               "rule_choice": x["rule_choice"], "rule_candidates": " ".join(map(str, x["cands"])),
                               "agrees_with_rule": (run == x["rule_choice"]) if run else "",
                               "in_rule_candidates": (run in x["cands"]) if run else "",
                               "rationale": (data or {}).get("rationale", ""), "status": log["status"],
                               "answer_source": log["answer_source"], "input_tokens": log["input_tokens"],
                               "output_tokens": log["output_tokens"], "message": log["message"]})
            if data:
                raw_judge.append({"incident_id": iid, "letters": letters, "answer": data,
                                  "model_version": entry.get("model_version", ""), "run_time": entry.get("run_time", ""),
                                  "usage": entry.get("usage", {})})
                if x["tier"] in JUDGED_TIERS:
                    judged[iid] = run

# ---------------------------------------------------------------- votes
def vote(answers: dict[int, dict], rep: int, field: str, key) -> tuple[list[dict], dict, bool]:
    need = len(answers) // 2 + 1 if len(answers) > 1 else 1
    first, count = {}, collections.Counter()
    for r in [rep] + sorted(a for a in answers if a != rep):
        seen = set()
        for item in answers[r]["answer"].get(field) or []:
            k = key(item)
            if k in seen:
                continue
            seen.add(k)
            count[k] += 1
            first.setdefault(k, item)
    kept = [k for k in count if count[k] >= need]
    if not kept:
        rep_items = answers[rep]["answer"].get(field) or []
        return rep_items, {str(key(i)): count[key(i)] for i in rep_items}, bool(rep_items)
    order = {k: n for n, k in enumerate(first)}
    kept.sort(key=order.get)
    return [first[k] for k in kept], {str(k): count[k] for k in kept}, False


norm = lambda s: " ".join((s or "").lower().split())
risk_key = lambda r: r["risk_id"]
context_key = lambda c: (c.get("class", ""), c.get("existing") or norm(c.get("value")))
stake_key = lambda s: s.get("existing") or norm(s.get("value"))

# ---------------------------------------------------------------- build
OUT.mkdir(parents=True, exist_ok=True)
out_profiles, out_raw, report = [], [], []
for iid, x in plan.items():
    if x["tier"] in JUDGED_TIERS and iid in judged:
        rep, decided = judged[iid], "sonnet"
    elif x["tier"] in JUDGED_TIERS:
        rep, decided = x["rule_choice"], "medoid-fallback"
    else:
        rep, decided = x["rule_choice"], "rule"
    answers = x["answers"]
    base = json.loads(json.dumps(answers[rep]))
    a = base["answer"]
    a["risks"], risk_votes, risk_low = vote(answers, rep, "risks", risk_key)
    a["contexts"], ctx_votes, ctx_low = vote(answers, rep, "contexts", context_key)
    a["affected_stakeholders"], st_votes, st_low = vote(answers, rep, "affected_stakeholders", stake_key)
    kept_risks = {r["risk_id"] for r in a["risks"]}
    a["risk_chain"] = [c for c in a.get("risk_chain") or [] if all(v in kept_risks for k, v in c.items() if k in ("from", "to", "cause", "effect"))]
    base["integration"] = {"tier": x["tier"], "answers_available": sorted(answers), "representative_run": rep,
                           "decided_by": decided, "workflow_votes": x["workflow_votes"], "skeleton_votes": x["skeleton_votes"],
                           "risk_votes": risk_votes, "risks_low_agreement": risk_low,
                           "context_votes": ctx_votes, "contexts_low_agreement": ctx_low,
                           "stakeholder_votes": st_votes, "stakeholders_low_agreement": st_low}
    out_profiles.append(base)
    if iid in raws[rep]:
        out_raw.append(raws[rep][iid])
    report.append({"incident_id": iid, "tier": x["tier"], "answers": len(answers), "representative_run": rep,
                   "decided_by": decided, "workflow_votes": x["workflow_votes"], "skeleton_votes": x["skeleton_votes"],
                   "risks": " ".join(f"{k}:{v}" for k, v in risk_votes.items()), "risks_low_agreement": risk_low,
                   "contexts_low_agreement": ctx_low, "stakeholders_low_agreement": st_low})

with (OUT / "profiles.jsonl").open("w", encoding="utf-8") as fh:
    fh.writelines(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n" for p in out_profiles)
with (OUT / "raw_profiles.jsonl").open("w", encoding="utf-8") as fh:
    fh.writelines(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n" for p in out_raw)
for name, rows in [("integration_report.csv", report), ("judge_log.csv", judge_rows)]:
    if rows:
        with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
with (OUT / "raw_judge.jsonl").open("w", encoding="utf-8") as fh:
    fh.writelines(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n" for p in raw_judge)
(OUT / "missing.txt").write_text("\n".join(missing) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- summary
dec = collections.Counter(p["integration"]["decided_by"] for p in out_profiles)
low = sum(p["integration"]["risks_low_agreement"] for p in out_profiles)
reps = collections.Counter(p["integration"]["representative_run"] for p in out_profiles)
print(f"wrote {OUT}: {len(out_profiles)} profiles; decided by {dict(dec)}; representative run {dict(sorted(reps.items()))}; "
      f"risks low agreement {low}")
spot = [r for r in judge_rows if r["purpose"] == "spot check" and r["chosen_run"]]
if spot:
    print(f"spot check (tier B): judge = rule {sum(r['agrees_with_rule'] for r in spot)}/{len(spot)}; "
          f"judge within the rule's candidates {sum(r['in_rule_candidates'] for r in spot)}/{len(spot)}")
for t in JUDGED_TIERS:
    t_rows = [r for r in judge_rows if r["purpose"] == "decide" and r["tier"] == t and r["chosen_run"]]
    if t_rows:
        print(f"tier {t}: judge = rule {sum(r['agrees_with_rule'] for r in t_rows)}/{len(t_rows)}; within the rule's "
              f"candidates {sum(r['in_rule_candidates'] for r in t_rows)}/{len(t_rows)}; "
              f"chosen runs {dict(collections.Counter(r['chosen_run'] for r in t_rows))}")
fresh = [r for r in judge_rows if r["answer_source"] == "api"]
if fresh:
    tin = sum(int(r["input_tokens"] or 0) for r in fresh)
    tout = sum(int(r["output_tokens"] or 0) for r in fresh)
    print(f"judge: {len(fresh)} new calls, {tin} input / {tout} output tokens "
          f"(${tin / 1e6 * 2 + tout / 1e6 * 10:.2f} at API Sonnet prices; through Claude Code this is plan usage)")
