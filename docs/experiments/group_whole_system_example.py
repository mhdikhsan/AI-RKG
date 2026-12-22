"""Apply whole-system grouping (profile_kg/grouping/whole_system.py) to real profiles.

Three branches: architecture only (BEAM anchors plus markers), application only (all context
dimensions), and the combination. A system B joins the group of system A when B contains A's whole
description. Groups are split by risk; minimum 3 incidents.

Profiles: by default the incident profiles stored with the 50 motifs of the 2026-12-06 run
(staging/motifs/motif_versions.jsonl, field "systems"); or a profiles.jsonl given as first argument,
with an output folder as second argument. No API calls. See docs/grouping_redesign.md.

Add --explicit to keep only risks named by a system's defining profiles (whose whole system is the
pattern); the group's incidents are then those profiles, and containing members count as support.
Add --all-explicit-risks to keep, for every system with at least the minimum members, each risk that
one of its explicit incidents names (even a single one).

AI agents: if agent_kinds.csv (from profile_kg/classify_agents.py) lies next to the given
profiles.jsonl, every Agent it classifies as "ai" gets the extra class AIAgent, so it lifts to
Agent[AIAgent]. Add --no-agent-kinds to ignore the file.

Run from the repo root:
  .venv/bin/python -I docs/experiments/group_whole_system_example.py
  .venv/bin/python -I docs/experiments/group_whole_system_example.py \
      profile_kg/llm_motif/output_rerun_20261217/profiles/profiles.jsonl docs/experiments/group_whole_system_rerun
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import yaml  # noqa: E402
from llm_motif.core import Vocab  # noqa: E402
from grouping.whole_system import BRANCHES, describe, whole_system_groups  # noqa: E402

EXPLICIT = "--explicit" in sys.argv
ALL_EXPLICIT_RISKS = "--all-explicit-risks" in sys.argv  # keep every risk an explicit incident names
AGENT_KINDS = "--no-agent-kinds" not in sys.argv
AIRISP = "--airisp" in sys.argv  # AIRISP-typed profiles: AIRISP vocabulary, markers and Capability (profile_kg/airisp_grouping.py)
sys.argv = [a for a in sys.argv if a not in ("--explicit", "--all-explicit-risks", "--no-agent-kinds", "--airisp")]
OUT = ROOT / (sys.argv[2] if len(sys.argv) > 2 else "docs/experiments/group_whole_system")
MIN_SUPPORT = int(sys.argv[3]) if len(sys.argv) > 3 else 3  # optional third argument
FOCUS = "aiid-1014"

cfg = yaml.safe_load((ROOT / "profile_kg/llm_motif/config.yaml").read_text())
profiles, titles = {}, {}
if len(sys.argv) > 1:
    for line in (ROOT / sys.argv[1]).read_text().splitlines():
        p = json.loads(line)
        profiles[p["incident_id"]] = {"incident_id": p["incident_id"], "answer": p["answer"]}
        titles[p["incident_id"]] = p.get("title", "")
    kinds_file = (ROOT / sys.argv[1]).parent / "agent_kinds.csv"
    if AGENT_KINDS and kinds_file.exists():
        ai = {(r["incident_id"], r["element_id"]) for r in csv.DictReader(kinds_file.open(encoding="utf-8"))
              if r["kind"] == "ai"}
        for iid, p in profiles.items():
            for e in p["answer"].get("elements", []):
                if e["class"] == "Agent" and (iid, e["id"]) in ai:
                    e["extra_classes"] = [*(e.get("extra_classes") or []), "AIAgent"]
        print(f"AI agents from {kinds_file.name}: {len(ai)}")
else:
    for line in (ROOT / "staging/motifs/motif_versions.jsonl").read_text().splitlines():
        for iid, s in (json.loads(line).get("systems") or {}).items():
            profiles.setdefault(iid, {"incident_id": iid, "answer": s["answer"]})
            titles[iid] = s.get("title", "")

no_ai = sorted(i for i, p in profiles.items() if (p["answer"].get("no_ai_system") or "").strip())
if no_ai:  # empty workflows define no pattern (whole_system skips empty descriptions); listed, not lost
    print(f"no AI system described ({len(no_ai)}, left out of the patterns): {' '.join(no_ai)}")
if AIRISP:
    sys.path.insert(0, str(ROOT / "profile_kg"))
    import airisp_grouping as ag  # noqa: E402
    vocab = ag.vocab()
    model_classes = {c for c in vocab.element_classes if "Model" in vocab.class_chain(c)}
    profiles = {i: ag.prepare(p, model_classes) for i, p in profiles.items()}
    settings, dims = ag.SETTINGS, ag.DIMENSIONS
    print(f"AIRISP: model classes {sorted(model_classes)}; dimensions {dims}")
else:
    vocab, settings, dims = Vocab(), cfg["group"].get("signature"), None
res = whole_system_groups(list(profiles.values()), vocab, settings, MIN_SUPPORT, dimensions=dims,
                          explicit=EXPLICIT, risk_support=1 if ALL_EXPLICIT_RISKS else None)
ctx = res["contextualiser"]

print(f"profiles: {len(profiles)}   minimum support: {MIN_SUPPORT}")
print(f"{'branch':13} {'systems':>8} {'with >=3 members':>17} {'groups (system+risk)':>21} {'not redundant':>14}")
for b in BRANCHES:
    c, g = res["branches"][b]["candidates"], res["branches"][b]["groups"]
    print(f"{b:13} {len(c):8} {sum(len(x['members']) >= MIN_SUPPORT for x in c):17} {len(g):21} "
          f"{sum(not x['redundant_with'] for x in g):14}")

print(f"\n== {FOCUS} lifted")
for b in BRANCHES:
    cands = res["branches"][b]["candidates"]
    own = next(c for c in cands if FOCUS in c["defined_by"])
    print(f"   {b}: {own['id']}  ({len(own['members'])} members)  {describe(b, own['key'], ctx)}")

for b in BRANCHES:
    br = res["branches"][b]
    cid = {c["id"]: c for c in br["candidates"]}
    groups = [g for g in br["groups"] if not g["redundant_with"]]
    print(f"\n==================== {b.upper()}: {len(groups)} groups (system + risk, >= {MIN_SUPPORT}, not redundant)")
    for c in br["candidates"]:
        gs = [g for g in groups if g["system"] == c["id"]]
        if not gs:
            continue
        print(f"\n{c['id']}  {len(c['members'])} members, defined by {len(c['defined_by'])}: {' '.join(c['defined_by'][:6])}"
              f"{' ...' if len(c['defined_by']) > 6 else ''}   parents: {' '.join(c['parents']) or '-'}")
        print(f"   {describe(b, c['key'], ctx)}")
        for g in gs:
            mark = "  <- " + FOCUS if FOCUS in g["incidents"].split() else ""
            print(f"   {g['number_of_incidents']:3}  {g['risk_id']}{mark}")

print(f"\n== groups with {FOCUS}")
for b in BRANCHES:
    br = res["branches"][b]
    cid = {c["id"]: c for c in br["candidates"]}
    for g in br["groups"]:
        if FOCUS in g["incidents"].split():
            red = f"   (redundant: {g['redundant_with']})" if g["redundant_with"] else ""
            print(f"   {g['group_id']:45} {g['number_of_incidents']:3}{red}")
            if not g["redundant_with"]:
                for i in g["incidents"].split():
                    print(f"        {i:10} {titles.get(i, '')[:80]}")

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "systems.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["branch", "system", "members", "defined_by", "parents", "description", "member_incidents"])
    for b in BRANCHES:
        for c in res["branches"][b]["candidates"]:
            w.writerow([b, c["id"], len(c["members"]), " ".join(c["defined_by"]), " ".join(c["parents"]),
                        describe(b, c["key"], ctx), " ".join(c["members"])])
with open(OUT / "groups.csv", "w", newline="", encoding="utf-8") as f:
    rows = [g for b in BRANCHES for g in res["branches"][b]["groups"]]
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)


def provenance(profiles_path: Path, ids: set[str]) -> dict:
    """Which profile data the grouping used and when its answers were generated. An answer's time is the
    cache entry's run_time (recorded since 2026-12-17 afternoon) or else the cache file's modification time,
    i.e. when the model's answer arrived. Cache entries are matched to profiles through raw_profiles.jsonl."""
    import collections
    import datetime as dt
    raw_file = profiles_path.parent / "raw_profiles.jsonl"
    manifest_file = profiles_path.parent / "MANIFEST.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.exists() else {}
    if not raw_file.exists() and manifest.get("source_version"):  # a re-typed version: answers come from its source
        raw_file = ROOT / manifest["source_version"].split()[0] / "raw_profiles.jsonl"
    raw = {}
    if raw_file.exists():
        for line in raw_file.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            raw[r["incident_id"]] = r["raw_answer"]
    meta = [json.loads(line) for line in profiles_path.read_text(encoding="utf-8").splitlines()]
    meta = [m for m in meta if m["incident_id"] in ids]
    by_tag = collections.defaultdict(list)
    for d in sorted((ROOT / "profile_kg/llm_motif").glob("cache*")):
        for f in d.glob("*.json"):
            e = json.loads(f.read_text(encoding="utf-8"))
            if e.get("tag") in ids:
                by_tag[e["tag"]].append((d.name, f, e))
    times, caches, unmatched = [], collections.Counter(), 0
    for m in meta:
        i = m["incident_id"]
        hit = [c for c in by_tag.get(i, []) if i in raw and json.loads(c[2]["text"]) == raw[i]]
        if not hit:
            unmatched += 1
            continue
        d, f, e = hit[0]
        t = dt.datetime.fromisoformat(e["run_time"]).astimezone() if e.get("run_time") else \
            dt.datetime.fromtimestamp(f.stat().st_mtime).astimezone()
        times.append(t)
        caches[d] += 1
    fmt = lambda t: t.strftime("%Y-%m-%d %H:%M %Z")
    hours = collections.Counter(t.strftime("%Y-%m-%d %H:00") for t in times)
    return {
        "profiles_file": str(profiles_path.relative_to(ROOT)) if profiles_path.is_relative_to(ROOT) else str(profiles_path),
        "profiles_file_written": fmt(dt.datetime.fromtimestamp(profiles_path.stat().st_mtime).astimezone()),
        "profiles": len(meta),
        "models": dict(collections.Counter(m.get("model_version", "") for m in meta)),
        "prompt_sha256": dict(collections.Counter(m.get("prompt_sha256", "")[:12] for m in meta)),
        "cache_dirs": dict(caches),
        "answers_generated_from": fmt(min(times)) if times else "",
        "answers_generated_to": fmt(max(times)) if times else "",
        "answers_by_hour": dict(sorted(hours.items())),
        "answers_without_cache_match": unmatched,
        "grouping_built": fmt(dt.datetime.now().astimezone()),
        "ontology": manifest.get("ontology"),
        "retype": ({k: manifest["retype"][k] for k in ("model", "effort", "cost_usd_config_prices")}
                   if manifest.get("retype") else None),
        "integration": ({"runs": len(caches), "tiers": dict(collections.Counter(m["integration"]["tier"] for m in meta)),
                         "decided_by": dict(collections.Counter(m["integration"]["decided_by"] for m in meta))}
                        if meta and all("integration" in m for m in meta) else None),
    }


if len(sys.argv) > 1:
    prov = provenance(ROOT / sys.argv[1], set(profiles))
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=2), encoding="utf-8")
    print(f"profiles: {prov['profiles_file']} ({prov['profiles']}); answers generated "
          f"{prov['answers_generated_from']} - {prov['answers_generated_to']}; models {prov['models']}; "
          f"prompt {list(prov['prompt_sha256'])}; caches {prov['cache_dirs']}; unmatched {prov['answers_without_cache_match']}")
print(f"\nwrote {OUT}/{{systems,groups}}.csv")
