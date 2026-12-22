"""Re-type the integrated profiles from the AIRKG vocabulary to AIRISP (plan steps 3-5).

Element classes are mapped by rules (crosswalk); every element keeps its old classes in `airkg_classes`.
One Haiku call per incident then (a) chooses the AIRISP application context values and Capabilities, using existing
values only, and (b) optionally refines elements to a subclass of a class they already have (e.g. Text ->
UnstructuredText), where the text supports it. Workflow structure, evidence and risks are not changed.

Usage (repo root):
    .venv/bin/python -I profile_kg/retype.py --ids=aiid-1,aiid-2 [--out=DIR] [--dry-run] [--effort=low]
    .venv/bin/python -I profile_kg/retype.py --test=10          (first 10 of the design subset, seeded order)
    .venv/bin/python -I profile_kg/retype.py --all
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

from vocab_airisp import load  # noqa: E402
from llm_mitigation.env import load_env  # noqa: E402
from llm_mitigation.providers import get_provider  # noqa: E402
from llm_mitigation.run import Cache  # noqa: E402
from llm_motif.core import load_cfg, stage_cfg, structure_text  # noqa: E402
from llm_motif.stages import call, incident_block  # noqa: E402

SRC = ROOT / "staging/profiles/integrated_20261217/profiles.jsonl"
CONFIG = ROOT / "profile_kg/llm_motif/config_prompt_v2.yaml"   # API provider, Haiku
CACHE = ROOT / "profile_kg/cache_retype"
ARGS = {a.split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else True) for a in sys.argv[1:]}
EFFORT = ARGS.get("--effort", "low")
MAX_PER_CLASS = {"RegulatoryContext": 2}   # every other context class: at most one value
MAX_CAPABILITIES = 3
ISSUE_MAX = int(ARGS.get("--issue-max", 300))  # 600 was used for avid-AVID-2026-R0496 (its notes exceeded 300 twice)

# ---------------------------------------------------------------- element rules (crosswalk; profile_kg/crosswalk)
RULES = {"Audio": "AudioData", "Video": "VideoData", "TimeSeries": "TimeSeriesData", "Image": "ImageData",
         "Preprocessing": "DataPreparation", "ContentGeneration": "Infer", "Prediction": "Infer", "Planning": "Infer",
         "Ranking": "Infer", "Guardrail": "Infer", "Retrieval": "Transform", "ToolInvocation": "Transform",
         "GenerativeModel": "Model", "RankingModel": "Model", "PretrainedModel": "Model",
         "GeneratedContent": "Output", "UserInput": "InputData", "ExternalData": "InputData",
         "RetrievedContext": "InputData", "KnowledgeSource": "Data", "SystemPrompt": "Data", "Credential": "Data"}
# PretrainedModel -> Model (not TrainedModel): the old meaning (reused, trained beforehand) differs; the
# PretrainedModel marker is derived from airkg_classes.

A = load()
V = A.v


def ancestors(c: str) -> set[str]:
    out, c = set(), V.class_parent.get(c, "")
    while c and c != "Element":
        out.add(c)
        c = V.class_parent.get(c, "")
    return out


def descendants(c: str) -> list[str]:
    return [x for x in A.element_classes if c in ancestors(x)]


def map_element(e: dict) -> dict:
    old = [e["class"], *e.get("extra_classes", [])]
    mapped = [RULES.get(c, c) for c in old]
    bad = [c for c in mapped if c not in A.element_classes]
    if bad:
        raise ValueError(f"{e['id']}: no AIRISP class for {bad}")
    keep = [c for c in dict.fromkeys(mapped) if not any(c in ancestors(o) for o in mapped if o != c)]
    main = RULES.get(e["class"], e["class"])
    main = main if main in keep else next(k for k in keep if main in ancestors(k) or k == main)
    return {**e, "class": main, "extra_classes": [c for c in keep if c != main], "airkg_classes": old}


def refinable(e: dict) -> dict[str, list[str]]:
    """Per current class of the element: the AIRISP subclasses it could be refined to."""
    return {c: d for c in [e["class"], *e["extra_classes"]] if (d := descendants(c))}

# ---------------------------------------------------------------- prompt
SYSTEM = f"""You re-type the description of one AI incident to a new version of an ontology.

The incident's AI system was already described as a workflow of elements (data, models, processes and agents). Its element classes were translated to the new ontology by rules. You do three things.

1. Application context. Choose the values that describe the setting of the AI system in the incident, from the lists below, using existing values only. Give at most one value per class (RegulatoryContext: at most two); leave a class out when the text gives no support for it. Values marked "grouping node" cannot be chosen. The previous description's context values and rationales are given as hints: they use an older vocabulary, so map their meaning, do not copy their names. Task is what the AI system does in the workflow where the failure shows up; prefer the most specific Task value the text supports. If no Task value describes that activity (for example driving a vehicle, controlling a machine or holding a conversation), leave Task out and say so in issues: do not pick a value that describes a different activity.
DeploymentEnvironment and RegulatoryContext only when the text states them. DeploymentEnvironment: `virtual_environment` for software used online, in apps, websites or other software; `physical_environment` for vehicles, robots, devices and sites in the physical world; `public_space` only for public physical places such as streets or stations; `cloud_location` only when the text names a cloud. RegulatoryContext only when the text names the law or a regulator acting under it.

2. Capabilities. A capability is something the AI system can do, e.g. face recognition or content generation. It is not an application context. Give the capabilities the text shows the system using in the incident, at most {MAX_CAPABILITIES}, existing values only; none if no listed capability fits. Use the most specific capability: `natural_language_generation` for generated text, `image_generation`, `video_generation` or `audio_generation` for those media, and `content_generation` only when no specific one fits (e.g. mixed or unstated kinds of content).

3. Refinements (optional). Some elements have a class with more specific subclasses in the new ontology. Refine an element only when the incident text clearly says which kind it is, e.g. Text -> UnstructuredText for a chat message, ImageData -> Static2DImage for a photo, Model -> LLM for a chatbot built on a language model. Choose only from the subclasses offered for that element. Do not refine on guesswork.

Rationales: one sentence each, citing what in the text supports the choice.

Element classes of the new ontology:
{A.element_classes_block()}

Application context values:
{A.context_values_block()}

Capabilities:
{A.capability_block()}"""

USER = """Incident:
{incident}

Workflow (element classes already in the new ontology):
{workflow}
Elements:
{elements}

Previous application context values (older vocabulary, as hints):
{contexts}

Elements that may be refined (element: current class -> allowed subclasses):
{refine}"""


def schema(elements: list[dict]) -> dict:
    ids = [e["id"] for e in elements if refinable(e)]
    values = sorted({i for c in A.context_classes for i in A.values[c]} - set(V.grouping))
    return {"type": "object", "additionalProperties": False,
            "required": ["contexts", "capabilities", "refinements", "issues"],
            "properties": {
                "contexts": {"type": "array", "items": {
                    "type": "object", "additionalProperties": False, "required": ["class", "value", "rationale"],
                    "properties": {"class": {"type": "string", "enum": A.context_classes},
                                   "value": {"type": "string", "enum": values},
                                   "rationale": {"type": "string", "maxLength": 400}}}},
                "capabilities": {"type": "array", "items": {
                    "type": "object", "additionalProperties": False, "required": ["value", "rationale"],
                    "properties": {"value": {"type": "string", "enum": [i for i, _, _ in A.capabilities]},
                                   "rationale": {"type": "string", "maxLength": 400}}}},
                "refinements": {"type": "array", **({} if ids else {"maxItems": 0}), "items": {
                    "type": "object", "additionalProperties": False, "required": ["id", "from", "to", "rationale"],
                    "properties": {"id": {"type": "string", "enum": ids or [""]}, "from": {"type": "string", "enum": A.element_classes},
                                   "to": {"type": "string", "enum": A.element_classes},
                                   "rationale": {"type": "string", "maxLength": 400}}}},
                "issues": {"type": "array", "items": {"type": "string", "maxLength": ISSUE_MAX}}}}


def check_for(elements: list[dict]):
    allowed = {e["id"]: refinable(e) for e in elements}
    value_class = {i: c for c in A.context_classes for i in A.values[c]}

    def check(d: dict) -> list[str]:
        errs = []
        per = collections.Counter()
        for c in d["contexts"]:
            if value_class.get(c["value"]) != c["class"]:
                errs.append(f"context value {c['value']} is not a {c['class']} value (it is a {value_class.get(c['value'])})")
            per[c["class"]] += 1
        errs += [f"{n} {k} values: give at most {MAX_PER_CLASS.get(k, 1)}" for k, n in per.items() if n > MAX_PER_CLASS.get(k, 1)]
        if len(d["capabilities"]) > MAX_CAPABILITIES:
            errs.append(f"{len(d['capabilities'])} capabilities: give at most {MAX_CAPABILITIES}")
        seen = set()
        for r in d["refinements"]:
            opts = allowed.get(r["id"], {})
            if r["from"] not in opts or r["to"] not in opts[r["from"]]:
                errs.append(f"refinement {r['id']} {r['from']} -> {r['to']} is not offered; offered: "
                            + "; ".join(f"{i}: {c} -> {', '.join(d)}" for i, o in allowed.items() for c, d in o.items()))
            if (r["id"], r["from"]) in seen:
                errs.append(f"element {r['id']} refined twice from {r['from']}")
            seen.add((r["id"], r["from"]))
        return errs
    return check


def prompt_for(p: dict, inc: dict, elements: list[dict]) -> str:
    a = {**p["answer"], "elements": elements}
    els = "\n".join(f"- {e['id']} {e['label']} ({' + '.join([e['class'], *e['extra_classes']])}); "
                    f"evidence: \"{e.get('evidence', '')}\"" for e in elements)
    ctx = "\n".join(f"- {c['class']}: {c.get('existing') if c.get('existing') not in ('', 'new') else c.get('value')}"
                    f" -- {c.get('rationale', '')}" for c in p["answer"].get("contexts", [])) or "(none)"
    ref = "\n".join(f"- {e['id']}: " + "; ".join(f"{c} -> {', '.join(d)}" for c, d in refinable(e).items())
                    for e in elements if refinable(e)) or "(none)"
    return USER.format(incident=incident_block(inc), workflow=structure_text(a, mark=False), elements=els,
                       contexts=ctx, refine=ref)


def apply(p: dict, elements: list[dict], d: dict) -> dict:
    els = json.loads(json.dumps(elements))
    for r in d["refinements"]:
        for e in els:
            if e["id"] == r["id"]:
                if e["class"] == r["from"]:
                    e["class"] = r["to"]
                else:
                    e["extra_classes"] = [r["to"] if c == r["from"] else c for c in e["extra_classes"]]
                e.setdefault("refined", []).append({"from": r["from"], "to": r["to"], "rationale": r["rationale"]})
    out = json.loads(json.dumps(p))
    out["answer"]["elements"] = els
    out["answer"]["airkg_contexts"] = p["answer"].get("contexts", [])
    out["answer"]["contexts"] = [{"class": c["class"], "existing": c["value"], "value": c["value"], "broader": "",
                                  "rationale": c["rationale"]} for c in d["contexts"]]
    out["answer"]["capabilities"] = d["capabilities"]
    out["retype"] = {"issues": d["issues"], "ontology": "airisp", "ontology_commit": A.manifest["commit"]}
    return out

# ---------------------------------------------------------------- run
def main() -> None:
    profiles = {json.loads(l)["incident_id"]: json.loads(l) for l in SRC.open(encoding="utf-8")}
    incidents = {r["incident_id"]: r for r in csv.DictReader((ROOT / "staging/incidents/incidents.csv").open(encoding="utf-8"))}
    if "--ids" in ARGS:
        ids = ARGS["--ids"].split(",")
    elif "--test" in ARGS:
        sub = [json.loads(l)["incident_id"] for l in (ROOT / "profile_kg/data/subset_v1/profiles.jsonl").open(encoding="utf-8")]
        ids = sorted(sub, key=lambda i: hashlib.sha256(f"retype-test/{i}".encode()).hexdigest())[:int(ARGS["--test"])]
    elif "--all" in ARGS:
        ids = sorted(profiles)
    else:
        raise SystemExit(__doc__)
    out_dir = ROOT / ARGS.get("--out", "profile_kg/data/retype_test" if "--all" not in ARGS else "profile_kg/data/retype_all")
    plan = []
    for i in ids:
        els = [map_element(e) for e in profiles[i]["answer"]["elements"]]
        plan.append((i, els, prompt_for(profiles[i], incidents[i], els)))
    print(f"{len(plan)} incidents; system prompt ~{len(SYSTEM) / 3.6:.0f} tokens; user prompt mean "
          f"~{sum(len(u) for _, _, u in plan) / len(plan) / 3.6:.0f} tokens; effort {EFFORT}")
    if "--dry-run" in ARGS:
        print("---- system ----\n" + SYSTEM + "\n---- user (" + plan[0][0] + ") ----\n" + plan[0][2])
        return
    load_env()
    cfg = load_cfg(CONFIG)
    scfg = stage_cfg(cfg, "profile")
    scfg["effort"], scfg["max_tokens"] = EFFORT, 8000
    provider, cache = get_provider(scfg), Cache(CACHE)

    def one(item):
        i, els, user = item
        return i, els, call(scfg, provider, cache, SYSTEM, user, schema(els), check_for(els), f"retype/{i}",
                            invalid_log=out_dir / "invalid_answers.jsonl")

    with ThreadPoolExecutor(int(cfg.get("concurrency") or 4)) as ex:
        results = list(ex.map(one, plan))
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, logs, raws = [], [], []
    for i, els, (data, entry, log) in results:
        logs.append({"incident_id": i, **{k: log[k] for k in ("status", "attempts", "answer_source", "input_tokens",
                                                              "output_tokens", "message")}})
        if data is None:
            continue
        rows.append(apply(profiles[i], els, data))
        raws.append({"incident_id": i, "answer": json.loads(entry["text"]), "model_version": entry.get("model_version", ""),
                     "run_time": entry.get("run_time", ""), "usage": entry.get("usage", {})})
    for name, items in (("profiles.jsonl", rows), ("raw_answers.jsonl", raws)):
        (out_dir / name).write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in items),
                                    encoding="utf-8")
    with (out_dir / "retype_log.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(logs[0]))
        w.writeheader()
        w.writerows(logs)
    api = [l for l in logs if l["answer_source"] == "api" and l["input_tokens"] != ""]
    tin = sum(int(l["input_tokens"]) for l in api)
    tout = sum(int(l["output_tokens"]) for l in api)
    print(f"wrote {out_dir}: {len(rows)} ok, {len(logs) - len(rows)} skipped; {len(api)} API calls, {tin} input / "
          f"{tout} output tokens, ${tin / 1e6 * 0.10 + tout / 1e6 * 0.50:.3f} at the config's Haiku prices "
          f"(-> ${(tin / 1e6 * 0.10 + tout / 1e6 * 0.50) / max(len(api), 1) * len(profiles):.2f} for all {len(profiles)})")


if __name__ == "__main__":
    main()
