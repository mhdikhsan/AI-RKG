"""Prototype: flow signature of a profile (BEAM anchor + markers per element, one triple per flow).
See docs/grouping_redesign.md, section 5.2.

Run from the repo root:
  PYTHONPATH=profile_kg/llm_motif:profile_kg/llm_mitigation .venv/bin/python docs/experiments/sig_proto.py \
      docs/experiments/aiid_1014/A_summary.json docs/experiments/aiid_1014/B_summary_plus_report.json
"""
import json, sys
from rdflib import URIRef, RDFS
from llm_motif.core import Vocab, element_types
v = Vocab(); o = v.onto
# BEAM kinds (most specific first) + risk-relevant markers
KINDS = ["Train", "Engineer", "Generate", "Infer", "Transform", "Process",
         "SemanticModel", "StatisticalModel", "Model", "Agent", "Data"]
MARKERS = ["PersonalData", "GenerativeModel"]
def sup(c): return {c} | {o.local(x) for x in o.g.transitive_objects(o.iri(c), RDFS.subClassOf) if isinstance(x, URIRef)}
def label(e):
    s = set().union(*(sup(c) for c in element_types(e)))
    k = next((k for k in KINDS if k in s), "?")
    m = [x for x in MARKERS if x in s]
    return k + (f"[{','.join(m)}]" if m else "")
for path in sys.argv[1:]:
    a = json.load(open(path))["answer"]
    lab = {e["id"]: label(e) for e in a["elements"]}
    print("==", path.split("/")[-1])
    for e in a["elements"]: print(f"   {e['id']}: {'+'.join(element_types(e)):45} -> {lab[e['id']]}")
    sig = sorted({(lab[f['from']], f['relation'], lab[f['to']]) for f in a["flows"]})
    print("   signature:"); [print("     ", *t) for t in sig]
