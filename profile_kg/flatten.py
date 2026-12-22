"""Flatten AIRISP-typed profiles into CSV tables for the RML mapping (mappings/profiles.rml.ttl).

Deterministic, no model calls. Each profile becomes a case (AIID: AIIncident;
AVID: AISystemAssessment) that concerns one AISystem, with one AIWorkflow and one
ArchitecturalContext. Element types are the AIRISP class plus the derived classes the grouping uses
(airisp_grouping.prepare: inference kind, GenerativeModel, PretrainedModel, ConfidentialData,
ToolInvocation, Retrieval) and AIAgent from agent_kinds.csv. Contexts go to the system or the workflow by
the AIRISP property for their class (Stakeholder: hasStakeholder on the system). A workflow with a single
inference step lets that step beam:perform the workflow's Task.
Profiles without elements (the record describes no AI system) make no case; they are listed in skipped.csv.
Each named risk becomes a RiskFinding: the risk IRI from staging/risks/risks.csv, the profile's failure
point (manifestsAt) and its affected stakeholders (affects; they are stated per incident, not per risk).

  .venv/bin/python -I profile_kg/flatten.py [--subset] [--out=DIR]
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import airisp_grouping as ag  # noqa: E402

ARGS = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[1:])
PROFILES = ROOT / "staging/profiles/integrated_20261217_airisp"
SUBSET = ROOT / "profile_kg/data/subset_v1/selection.csv"
BASE = "https://w3id.org/airisp/data/"          # placeholder until the IRI base is agreed
A = "https://w3id.org/airisp#"
BEAM = "http://w3id.org/beam/core#"
ACTIVITY = {"profile": BASE + "activity/profile-integration-20261217",
            "retype": BASE + "activity/retype-airisp-20261217"}
INFER_KINDS = {"Infer", *ag.INFER_KINDS}
CASE = {"aiid": "AIIncident", "avid": "AISystemAssessment"}
TABLES = {
    "cases": ["case", "class", "identifier", "name", "date", "source", "license", "system", "tier"],
    "systems": ["system", "workflow", "architecture"],
    "system_contexts": ["system", "property", "value"],
    "workflow_contexts": ["workflow", "property", "value"],
    "elements": ["element", "architecture", "name", "evidence"],
    "element_types": ["element", "class"],
    "flows": ["source_element", "property", "target_element"],
    "performs": ["element", "task"],
    "findings": ["finding", "case", "risk", "confidence", "manifests_at"],
    "finding_stakeholders": ["finding", "stakeholder"],
    "activities": ["activity", "label"],
    "case_activities": ["case", "activity"],
}


def load_profiles() -> list[dict]:
    ps = [json.loads(line) for line in (PROFILES / "profiles.jsonl").read_text(encoding="utf-8").splitlines()]
    if "--subset" in ARGS:
        keep = {r["incident_id"] for r in csv.DictReader(SUBSET.open(encoding="utf-8"))}
        ps = [p for p in ps if p["incident_id"] in keep]
    return sorted(ps, key=lambda p: p["incident_id"])


def main() -> None:
    out = Path(ARGS.get("--out", ROOT / ("profile_kg/data/rdf_subset/tables" if "--subset" in ARGS
                                          else "profile_kg/data/rdf_all/tables")))
    out.mkdir(parents=True, exist_ok=True)
    vocab = ag.vocab()
    known_classes = set(vocab.element_classes)
    model_classes = {c for c in vocab.element_classes if "Model" in vocab.class_chain(c)}
    incidents = {r["incident_id"]: r for r in csv.DictReader((ROOT / "staging/incidents/incidents.csv").open(encoding="utf-8-sig"))}
    risk_iri = {r["nexus_id"]: r["iri"] for r in csv.DictReader((ROOT / "staging/risks/risks.csv").open(encoding="utf-8-sig"))}
    ai_agents = {(r["incident_id"], r["element_id"]) for r in csv.DictReader((PROFILES / "agent_kinds.csv").open(encoding="utf-8"))
                 if r["kind"] == "ai"}
    rows = {t: [] for t in TABLES}
    rows["activities"] = [{"activity": ACTIVITY["profile"], "label": "Three Haiku profile runs, integrated per incident (rule or Sonnet judge)"},
                          {"activity": ACTIVITY["retype"], "label": "Re-typing to AIRISP (rules and Haiku)"}]
    notes = Counter()

    skipped = []
    for raw in load_profiles():
        iid = raw["incident_id"]
        if not raw["answer"]["elements"]:  # the profile found no AI system in the record: no case is made
            skipped.append({"incident_id": iid, "title": raw.get("title", ""),
                            "reason": "no AI system described: " + " ".join(raw["answer"].get("issues") or [])[:300]})
            continue
        p = ag.prepare(raw, model_classes)
        a, rec = p["answer"], incidents[iid]
        case, sys_, wf = f"{BASE}case/{iid}", f"{BASE}system/{iid}", f"{BASE}system/{iid}/workflow"
        arch = f"{BASE}system/{iid}/architecture"
        cls = CASE[raw["source"]]
        url = raw.get("url") or rec.get("url") or ""
        rows["cases"].append({"case": case, "class": A + cls, "identifier": iid, "name": raw.get("title") or rec["title"],
                              "date": rec.get("date", ""), "license": rec.get("license", ""), "system": sys_,
                              "source": url if raw["source"] == "aiid" else "",  # AVID's url is the test tool, not the report
                              "tier": raw["integration"]["tier"]})
        rows["case_activities"] += [{"case": case, "activity": ACTIVITY[k]} for k in ("profile", "retype")]
        rows["systems"].append({"system": sys_, "workflow": wf, "architecture": arch})

        el = f"{BASE}system/{iid}/"
        ids = {e["id"] for e in a["elements"]}
        for e in a["elements"]:
            rows["elements"].append({"element": el + e["id"], "architecture": arch, "name": e.get("label", ""),
                                     "evidence": e.get("evidence", "")})
            types = [e["class"], *(e.get("extra_classes") or [])]
            if e["class"] == "Agent" and (iid, e["id"]) in ai_agents:
                types.append("AIAgent")
            for t in dict.fromkeys(types):
                if t not in known_classes and t not in ag.SETTINGS["markers"]:
                    notes[f"unknown class {t}"] += 1
                    continue
                rows["element_types"].append({"element": el + e["id"], "class": A + t})
        for f in a["flows"]:
            if f["from"] in ids and f["to"] in ids:
                rows["flows"].append({"source_element": el + f["from"], "property": A + f["relation"], "target_element": el + f["to"]})
            else:
                notes["flow with unknown element"] += 1

        task = None
        for c in a.get("contexts") or []:
            v = c.get("existing")
            if not v or v == "new":
                notes["context without existing value"] += 1
                continue
            prop, where = vocab.context_property(c["class"])
            if where == "system":
                rows["system_contexts"].append({"system": sys_, "property": A + prop, "value": A + v})
            else:
                rows["workflow_contexts"].append({"workflow": wf, "property": A + prop, "value": A + v})
            if c["class"] == "Task":
                task = v
        stakeholders = sorted({s["existing"] for s in a.get("affected_stakeholders") or [] if s.get("existing") not in (None, "", "new")})
        notes["stakeholder without existing value"] += sum(1 for s in a.get("affected_stakeholders") or [] if s.get("existing") == "new")
        rows["system_contexts"] += [{"system": sys_, "property": A + "hasStakeholder", "value": A + s} for s in stakeholders]
        steps = [e for e in a["elements"] if e["class"] in INFER_KINDS]
        if task and len(steps) == 1:
            rows["performs"].append({"element": el + steps[0]["id"], "task": A + task})
        elif task and len(steps) > 1:
            notes["Task not given to a step (several inference steps)"] += 1

        fp = a.get("failure_point") if a.get("failure_point") in ids else ""
        for r in a.get("risks") or []:
            fid = f"{case}/finding/{r['risk_id']}"
            rows["findings"].append({"finding": fid, "case": case, "risk": risk_iri[r["risk_id"]],
                                     "confidence": r.get("confidence", ""), "manifests_at": el + fp if fp else ""})
            rows["finding_stakeholders"] += [{"finding": fid, "stakeholder": A + s} for s in stakeholders]

    for t, cols in TABLES.items():
        with (out / f"{t}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, cols)
            w.writeheader()
            w.writerows(rows[t])
    with (out / "skipped.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["incident_id", "title", "reason"])
        w.writeheader()
        w.writerows(skipped)
    print(f"wrote {out}: " + ", ".join(f"{t} {len(rows[t])}" for t in TABLES) + f"; skipped {len(skipped)} (skipped.csv)")
    for k, v in sorted(notes.items()):
        print(f"  note: {k}: {v}")


if __name__ == "__main__":
    main()
