"""Export one profile answer as AIRKG Turtle with the repo exporter (check.systems_graph).
See docs/grouping_redesign.md, section 5.1.

Run from the repo root:
  PYTHONPATH=profile_kg/llm_motif:profile_kg/llm_mitigation .venv/bin/python docs/experiments/export_1014.py \
      docs/experiments/aiid_1014/B_summary_plus_report.json docs/experiments/aiid_1014/aiid-1014.ttl
"""
import json, sys
from llm_motif.core import Vocab
from llm_motif.check import systems_graph
d = json.load(open(sys.argv[1]))
ans = d.get("answer", d)
p = {"incident_id": "aiid-1014", "title": "AI-generated nude images of students (Malta)", "url": "https://incidentdatabase.ai/cite/1014/", "answer": ans}
g = systems_graph(Vocab(), [p])
open(sys.argv[2], "w").write(g.serialize(format="turtle"))
print(len(g), "triples")
