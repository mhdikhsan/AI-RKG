"""Select a small, deterministic design subset of the integrated profiles, for designing their RDF transformation.

The subset covers every case the transformation has to handle: each source and tier, each process anchor and
marker, AI agents, new context values, risk chains, missing failure points and so on. It also holds three whole
architecture patterns (all of their explicit incidents), so that pattern -> motif mapping can be designed on
complete groups.

Usage (repo root):
    .venv/bin/python -I profile_kg/select_subset.py [--out=profile_kg/data/subset_v1]
Input (frozen): staging/profiles/integrated_20261217/ (profiles, agent kinds, page_20261217/ grouping data)
and staging/risks/risks.csv.
"""
import collections
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import yaml  # noqa: E402
from llm_motif.core import Vocab  # noqa: E402
from grouping.graph_pattern import merge_twins, profile_graph  # noqa: E402
from grouping.signature import Signer  # noqa: E402

SRC = ROOT / "staging/profiles/integrated_20261217"
PAGE = SRC / "page_20261217"
OUT = ROOT / next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--out=")), "profile_kg/data/subset_v1")
SEED = "profile-kg-subset-v1"
FIXED = {"aiid-1014": "pipeline test incident (generative model, used in all trials)",
         "aiid-1424": "AI agent with tool invocation (pattern with an AI agent)",
         "aiid-1642": "AI agent with tool invocation (pattern with an AI agent)"}
N_PATTERNS = 3


def order(iid: str) -> str:
    return hashlib.sha256(f"{SEED}/{iid}".encode()).hexdigest()


profiles = {json.loads(line)["incident_id"]: json.loads(line) for line in (SRC / "profiles.jsonl").open(encoding="utf-8")}
kinds = list(csv.DictReader((SRC / "agent_kinds.csv").open(encoding="utf-8")))
ai_agents = {(r["incident_id"], r["element_id"]) for r in kinds if r["kind"] == "ai"}
systems = list(csv.DictReader((PAGE / "systems.csv").open(encoding="utf-8")))
groups = list(csv.DictReader((PAGE / "groups.csv").open(encoding="utf-8")))
patterns = json.load((PAGE / "patterns.json").open(encoding="utf-8"))
sig_cfg = yaml.safe_load((ROOT / "profile_kg/llm_motif/config_prompt_v2.yaml").read_text())["group"].get("signature")
signer = Signer(Vocab(), sig_cfg)

# ---------------------------------------------------------------- features per incident
def features(iid: str, p: dict) -> set[str]:
    a, i = p["answer"], p["integration"]
    labels = merge_twins(profile_graph(signer, a)).labels
    f = {f"source:{p['subset']}", f"tier:{i['tier']}", f"decided_by:{i['decided_by']}",
         f"confidence:{a.get('confidence', '')}"}
    for lab in labels:
        anchor, _, marks = lab.partition("[")
        f.add(f"anchor:{anchor}")
        f.update(f"marker:{m}" for m in marks.rstrip("]").split(",") if m)
    if any((iid, e["id"]) in ai_agents for e in a["elements"]):
        f.add("ai_agent")
    if not any(e["class"] == "Agent" for e in a["elements"]):
        f.add("no_agent")
    if any(c.get("existing") == "new" for c in a.get("contexts", [])):
        f.add("new_context_value")
    f.update(f"context:{c['class']}" for c in a.get("contexts", []))
    if a.get("risk_chain"):
        f.add("risk_chain")
    if not a.get("failure_point"):
        f.add("no_failure_point")
    if i.get("risks_low_agreement"):
        f.add("risks_low_agreement")
    if not a.get("affected_stakeholders"):
        f.add("no_stakeholder")
    if len(a.get("affected_stakeholders", [])) >= 2:
        f.add("several_stakeholders")
    if len(a.get("risks", [])) >= 4:
        f.add("many_risks")
    if len(a["elements"]) >= 8:
        f.add("large_workflow")
    if any(e.get("extra_classes") for e in a["elements"]):
        f.add("extra_classes")
    if any(not (e.get("evidence") or "").strip() for e in a["elements"]):
        f.add("implied_element")
    cats = {r["risk_id"].split("-")[0] for r in a.get("risks", [])}
    f.update(f"risk_catalogue:{c}" for c in cats)
    return f


feat = {iid: features(iid, p) for iid, p in profiles.items()}
chosen: dict[str, list[str]] = {}


def take(iid: str, why: str) -> None:
    chosen.setdefault(iid, []).append(why)


for iid, why in FIXED.items():
    take(iid, why)

# ---------------------------------------------------------------- whole patterns (layer 2: pattern -> motif)
# Architecture patterns with 3-5 explicit incidents and a specific risk row (>= 3 explicit incidents, lift >= 3),
# preferring different anchors and markers; all explicit incidents of each are taken.
specific = collections.defaultdict(list)
for r in patterns:
    if r["b"] == "AR" and r["exn"] >= 3 and r["lift"] >= 3:
        specific[r["sys"]].append(r)
sysrec = {s["system"]: s for s in systems if s["branch"] == "architecture"}
cands = sorted((s for s in specific if 3 <= len(sysrec[s]["defined_by"].split()) <= 5),
               key=lambda s: hashlib.sha256(f"{SEED}/{s}".encode()).hexdigest())
picked, seen_desc = [], set()
for s in cands:
    desc = sysrec[s]["description"]
    key = ("GenerativeModel" in desc, "PersonalData" in desc, "Train" in desc, "Agent" in desc)
    if key in seen_desc:
        continue
    seen_desc.add(key)
    picked.append(s)
    for iid in sysrec[s]["defined_by"].split():
        take(iid, f"explicit incident of pattern {s}")
    if len(picked) == N_PATTERNS:
        break

# ---------------------------------------------------------------- greedy coverage of the remaining features
all_feats = sorted(set().union(*feat.values()))
covered = set().union(*(feat[i] for i in chosen))
for f in all_feats:
    if f in covered:
        continue
    iid = min((i for i in profiles if f in feat[i]), key=order)
    take(iid, f"covers {f}")
    covered |= feat[iid]

# ---------------------------------------------------------------- write
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
ids = sorted(chosen)
with (OUT / "profiles.jsonl").open("w", encoding="utf-8") as fh:
    fh.writelines(json.dumps(profiles[i], ensure_ascii=False, sort_keys=True) + "\n" for i in ids)
with (OUT / "agent_kinds.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(kinds[0]))
    w.writeheader()
    w.writerows(r for r in kinds if r["incident_id"] in chosen)
with (OUT / "selection.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["incident_id", "source", "tier", "reasons", "features"])
    for i in ids:
        p = profiles[i]
        w.writerow([i, p["subset"], p["integration"]["tier"], " | ".join(chosen[i]), " ".join(sorted(feat[i]))])
# patterns that the subset's incidents define explicitly, and all their risk rows
sub = set(ids)
pat = [s for s in systems if set(s["defined_by"].split()) & sub]
pat_ids = {(s["branch"], s["system"]) for s in pat}
for name, rows in [("systems.csv", pat), ("groups.csv", [g for g in groups if (g["branch"], g["system"]) in pat_ids])]:
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
risk_ids = {r["risk_id"] for i in ids for r in profiles[i]["answer"]["risks"]}
risk_rows = [r for r in csv.DictReader((ROOT / "staging/risks/risks.csv").open(encoding="utf-8-sig")) if r["nexus_id"] in risk_ids]
with (OUT / "risks.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(risk_rows[0]))
    w.writeheader()
    w.writerows(risk_rows)
missing = sorted(set(all_feats) - covered)
manifest = {"name": OUT.name, "seed": SEED, "source": str(SRC.relative_to(ROOT)), "incidents": len(ids),
            "by_source": dict(collections.Counter(profiles[i]["subset"] for i in ids)),
            "by_tier": dict(collections.Counter(profiles[i]["integration"]["tier"] for i in ids)),
            "whole_patterns": picked, "patterns_with_explicit_subset_incidents": len(pat),
            "risks": len(risk_rows), "features_covered": len(covered & set(all_feats)), "features_total": len(all_feats),
            "features_missing": missing,
            "files": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(OUT.iterdir())}}
(OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: manifest[k] for k in manifest if k != "files"}, indent=1))
