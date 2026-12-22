"""Apply flow-signature grouping (profile_kg/grouping/signature.py) to real profiles.

Profiles: the incident profiles stored with the 50 motifs of the 2026-12-06 run
(staging/motifs/motif_versions.jsonl, field "systems"), plus the two aiid-1014 pilot profiles.
No API calls. See docs/grouping_redesign.md.

Run from the repo root:
  PYTHONPATH=profile_kg/llm_motif:profile_kg/llm_mitigation .venv/bin/python -I docs/experiments/group_signature_example.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import yaml  # noqa: E402
from llm_motif.core import Vocab  # noqa: E402
from grouping.signature import fmt, signature_groups  # noqa: E402

OUT = ROOT / "docs/experiments/group_signature"
MIN_SUPPORT = 5

cfg = yaml.safe_load((ROOT / "profile_kg/llm_motif/config.yaml").read_text())
settings = cfg["group"].get("signature") or {}

profiles = {}
for line in (ROOT / "staging/motifs/motif_versions.jsonl").read_text().splitlines():
    for iid, s in (json.loads(line).get("systems") or {}).items():
        profiles.setdefault(iid, {"incident_id": iid, "answer": s["answer"], "title": s.get("title", "")})
pilot = {f"pilot-1014-{k}": ROOT / f"docs/experiments/aiid_1014/{f}.json"
         for k, f in (("A", "A_summary"), ("B", "B_summary_plus_report"))}

vocab = Vocab()
res = signature_groups(list(profiles.values()), vocab, settings, min_support=MIN_SUPPORT)
signer, sigs = res["signer"], res["signatures"]
if signer.missing:
    print(f"markers not in the ontology (only matched through aliases): {', '.join(signer.missing)}")

# old shape groups from the 7 Dec run, for comparison
old = {r["motif_id"]: r for r in csv.DictReader(open(ROOT / "profile_kg/llm_motif/output/groups/groups.csv", encoding="utf-8-sig"))
       if r["motif_id"]}
m6 = set(old["M-0006"]["incidents"].split())

print(f"\nprofiles: {res['profiles']}  distinct signatures: {len(set(sigs.values()))}  "
      f"L1 structures (>= {MIN_SUPPORT}): {len(res['l1'])}  too generic: {sum(r['too_generic'] for r in res['l1'])}  "
      f"L2 structure+risk: {len(res['l2'])}")

print("\n== aiid-1014: signatures")
for name in ["aiid-1014", *pilot]:
    ans = profiles[name]["answer"] if name in profiles else json.load(open(pilot[name]))["answer"]
    lab = signer.element_labels(ans)
    print(f"-- {name}" + ("  (7 Dec profile, summary only)" if name == "aiid-1014" else ""))
    for e in ans["elements"]:
        print(f"   {e['id']}: {'+'.join([e['class'], *e.get('extra_classes', [])]):45} -> {lab[e['id']]}")
    print("   signature:", fmt(signer.signature(ans)))

l1 = {r["group_id"]: r for r in res["l1"]}
with_1014 = [r for r in res["l1"] if "aiid-1014" in r["incidents"].split()]
print("\n== L1 structures that contain aiid-1014 (smallest first)")
for r in with_1014:
    ms = set(r["incidents"].split())
    print(f"{r['group_id']}  n={r['number_of_incidents']:3} share={r['share']:.2f}{'  TOO GENERIC' if r['too_generic'] else ''}"
          f"  parents={r['parents'] or '-'}  in old M-0006: {len(ms & m6)}")
    print(f"     pattern: {r['pattern']}")
    print(f"     risks:   {r['risks'][:300]}")

# leaves: structures with aiid-1014 that are not the parent of another structure with aiid-1014
parent_ids = {q for r in with_1014 for q in r["parents"].split()}
leaves = [r for r in with_1014 if r["group_id"] not in parent_ids and not r["too_generic"]]
stored6 = m6 & set(profiles)
print(f"\n== most specific structures with aiid-1014 (leaves): {' '.join(r['group_id'] for r in leaves)}")
print(f"   old M-0006 members with a stored profile: {len(stored6)}")
for best in leaves:
    ms = set(best["incidents"].split())
    print(f"\n-- {best['group_id']}  ({best['number_of_incidents']} incidents)  {best['pattern']}")
    print(f"   old M-0006 (stored) in it: {len(ms & stored6)} of {len(stored6)}")
    if stored6 - ms:
        print(f"   old M-0006 (stored), not in it: {' '.join(sorted(stored6 - ms))}")
    print(f"   in it, not in old M-0006: {' '.join(sorted(ms - m6)) or '-'}")
    print("   L2 (structure + risk):")
    for r in res["l2"]:
        if r["parent"] == best["group_id"]:
            print(f"      {r['risk_id']:32} n={r['number_of_incidents']:3}  {r['incidents']}")
    print("   members:")
    for m in sorted(ms):
        print(f"      {m}{' *' if m in m6 else '  '} {profiles[m]['title'][:85]}")
print("\n   (* = member of the old M-0006 group)")

OUT.mkdir(parents=True, exist_ok=True)
for name, rows in (("l1_structures.csv", res["l1"]), ("l2_structure_risk.csv", res["l2"])):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
with open(OUT / "signatures.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["incident_id", "signature"])
    for k in sorted(sigs):
        w.writerow([k, fmt(sigs[k])])
print(f"\nwritten: {OUT.relative_to(ROOT)}/l1_structures.csv, l2_structure_risk.csv, signatures.csv")
