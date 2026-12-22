"""Apply graph-pattern grouping (profile_kg/grouping/graph_pattern.py) to real profiles,
and compare it with flow-signature (triple set) grouping.

Profiles: the incident profiles stored with the 50 motifs of the 2026-12-06 run
(staging/motifs/motif_versions.jsonl, field "systems"). No API calls. See docs/grouping_redesign.md.

Run from the repo root:
  .venv/bin/python -I docs/experiments/group_graph_example.py
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import yaml  # noqa: E402
from llm_motif.core import Vocab  # noqa: E402
from grouping.graph_pattern import embeds, fmt_graph, from_canon, graph_groups  # noqa: E402
from grouping.signature import expand, signature_groups  # noqa: E402

OUT = ROOT / "docs/experiments/group_graph"
MIN_SUPPORT = 5
FOCUS = "aiid-1014"

cfg = yaml.safe_load((ROOT / "profile_kg/llm_motif/config.yaml").read_text())
settings = cfg["group"].get("signature") or {}

profiles, titles = {}, {}
for line in (ROOT / "staging/motifs/motif_versions.jsonl").read_text().splitlines():
    for iid, s in (json.loads(line).get("systems") or {}).items():
        profiles.setdefault(iid, {"incident_id": iid, "answer": s["answer"]})
        titles[iid] = s.get("title", "")

vocab = Vocab()
res = graph_groups(list(profiles.values()), vocab, settings, min_support=MIN_SUPPORT)
tri = signature_groups(list(profiles.values()), vocab, settings, min_support=MIN_SUPPORT)
graphs, l1, l2 = res["graphs"], res["l1"], res["l2"]
by_id = {r["group_id"]: r for r in l1}

procs = Counter(sum(1 for x in g.labels if x.split("[")[0] in
                    {"Train", "Engineer", "Generate", "Infer", "Transform", "Process"}) for g in graphs.values())
print(f"profiles: {res['profiles']}  (processes per profile: {dict(sorted(procs.items()))})")
print(f"graph patterns  (L1, >= {MIN_SUPPORT}): {len(l1)}  too generic: {sum(r['too_generic'] for r in l1)}  "
      f"L2 graph+risk: {len(l2)}")
print(f"triple patterns (L1, >= {MIN_SUPPORT}): {len(tri['l1'])}  too generic: {sum(r['too_generic'] for r in tri['l1'])}  "
      f"L2 structure+risk: {len(tri['l2'])}")


def triple_members(code) -> set[str]:
    """Members if the same pattern were matched as a set of triples (no node identity)."""
    g = from_canon(code)
    need = expand((g.labels[a], r, g.labels[b]) for a, r, b in g.edges)
    return {k for k, s in tri["signatures"].items() if need <= s}


def show(r, indent="   "):
    flag = "  TOO GENERIC" if r["too_generic"] else ""
    print(f"{r['group_id']}  n={r['number_of_incidents']:3d} share={r['share']:.2f}{flag}  "
          f"nodes={r['nodes']} edges={r['edges']} processes={r['processes']}  parents={r['parents'] or '-'}")
    print(f"{indent}{r['pattern']}")
    print(f"{indent}risks: {r['risks'][:160]}")


# 1. the focus incident
g = graphs[FOCUS]
print(f"\n== {FOCUS} as a graph")
print("   " + fmt_graph(g))
mine = [r for r in l1 if FOCUS in r["incidents"].split()]
print(f"\n== graph patterns that occur in {FOCUS} ({len(mine)})")
for r in mine:
    show(r)
leaves = [r for r in mine if not r["too_generic"]
          and not any(r["group_id"] in o["parents"].split() for o in mine)]
print(f"\n== most specific patterns with {FOCUS}: {' '.join(r['group_id'] for r in leaves)}")
for r in leaves:
    p = from_canon(r["_code"])
    m = embeds(p, g)
    print(f"-- {r['group_id']}  mapping: " + ", ".join(f"{p.names[i]}->{g.names[j]}" for i, j in sorted(m.items())))
    for x in [x for x in l2 if x["parent"] == r["group_id"]]:
        print(f"   L2 {x['group_id']}: {x['number_of_incidents']}")
    for i in r["incidents"].split():
        print(f"      {i:10} {titles.get(i, '')[:85]}")

# 2. patterns with more than one process: what triples cannot say
multi = [r for r in l1 if r["processes"] >= 2 and not r["too_generic"]]
print(f"\n== patterns that connect two or more processes ({len(multi)})")
for r in multi:
    show(r)

# 3. where node identity changes membership
print("\n== patterns whose members differ when matched as triples (no node identity)")
diff = 0
for r in l1:
    gm, tm = set(r["incidents"].split()), triple_members(r["_code"])
    if gm != tm:
        diff += 1
        extra = sorted(tm - gm)
        print(f"{r['group_id']}  graph {len(gm)}  triples {len(tm)}  only as triples: {' '.join(extra)}")
        print(f"   {r['pattern']}")
        for i in extra[:3]:
            print(f"      {i}: {fmt_graph(graphs[i])}")
print(f"{diff} of {len(l1)} patterns differ")

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "l1_graph_patterns.csv", "w", newline="", encoding="utf-8") as f:
    cols = [k for k in l1[0] if not k.startswith("_")]
    w = csv.DictWriter(f, cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(l1)
with open(OUT / "l2_graph_risk.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(l2[0]))
    w.writeheader()
    w.writerows(l2)
with open(OUT / "graphs.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["incident_id", "title", "graph"])
    for k in sorted(graphs):
        w.writerow([k, titles.get(k, ""), fmt_graph(graphs[k])])
print(f"\nwrote {OUT.relative_to(ROOT)}/{{l1_graph_patterns,l2_graph_risk,graphs}}.csv")
