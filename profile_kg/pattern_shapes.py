"""Generate a SHACL shape per risk pattern: it flags an AI system (incident, assessment or design) whose
description contains the pattern, i.e. a system that potentially has the pattern's risk.

The shape follows the grouping's containment rule (profile_kg/llm_motif/llm_motif/whole_system.py):
- every pattern element maps to a *different* element of the system's architecture whose class is the same or
  more specific (rdfs:subClassOf*); a marker is a class (Data[PersonalData] needs a PersonalData element,
  Model[GenerativeModel] a GenerativeModel; the grouping's alias LLM is the axiom LLM ⊑ GenerativeModel);
- every flow of the pattern (uses, produces, participatedIn) is present between the mapped elements;
- every context value of the pattern is on the system or workflow, as the same or a narrower value (skos:broader*).
The message names the risk, the pattern's evidence (incidents) and the pattern element where the risk manifests
(the element the explicit incidents' failure points map to most often). That element is text in the message,
not a query variable, so a flagged workflow gets exactly one warning.

  .venv/bin/python -I profile_kg/pattern_shapes.py --all       # patterns.ttl and shapes.ttl for every pattern and risk
  .venv/bin/python -I profile_kg/pattern_shapes.py --pattern=CO-265 --risk=atlas-nonconsensual-use [--check] [--case=aiid-1014]

Each shape links to its airisp:RiskPattern (dct:source), which carries the statistics (support, share, lift) and
the evidence (prov:wasDerivedFrom the findings), so profile_kg/select_shapes.py can choose shapes by them. Shapes of
patterns specific to their risk (lift >= 3, at least 3 incidents naming it) are sh:Warning, the others sh:Info.

--check runs the shape's query over all mapped cases (data/rdf_all/cases.nt) and compares the flagged systems with
the pattern's members in the grouping, then validates one system (--case) alone with the shape, as a user would.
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
from llm_motif.graph_pattern import embeds, from_canon  # noqa: E402
from llm_motif.whole_system import whole_system_groups  # noqa: E402
from pattern_render import export_data, render  # noqa: E402

ARGS = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[1:])
PROFILES = ROOT / "staging/profiles/integrated_20261217_airisp"
OUT = ROOT / "profile_kg/data/pattern_shapes"
A = "https://w3id.org/airisp#"
BRANCH = {"AR": "architecture", "AP": "application", "CO": "combination"}


def grouping():
    vocab = ag.vocab()
    model_classes = {c for c in vocab.element_classes if "Model" in vocab.class_chain(c)}
    ai = {(r["incident_id"], r["element_id"]) for r in csv.DictReader((PROFILES / "agent_kinds.csv").open(encoding="utf-8"))
          if r["kind"] == "ai"}
    profiles = []
    for line in (PROFILES / "profiles.jsonl").read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        for e in p["answer"]["elements"]:
            if e["class"] == "Agent" and (p["incident_id"], e["id"]) in ai:
                e["extra_classes"] = [*(e.get("extra_classes") or []), "AIAgent"]
        profiles.append(ag.prepare({"incident_id": p["incident_id"], "answer": p["answer"]}, model_classes))
    res = whole_system_groups(profiles, vocab, ag.SETTINGS, 1, dimensions=ag.DIMENSIONS, risk_support=1)
    return vocab, {p["incident_id"]: p for p in profiles}, res


def failure_node(code, members, graph, profiles) -> int | None:
    """The pattern element that the members' failure points map to most often."""
    p, votes = from_canon(code), Counter()
    for i in sorted(members):
        m = embeds(p, graph[i])
        fp = profiles[i]["answer"].get("failure_point")
        if m is None or not fp:
            continue
        for pn, gn in m.items():
            if graph[i].names[gn] == fp:
                votes[pn] += 1
    return min(votes, key=lambda n: (-votes[n], n)) if votes else None  # ties: the lowest pattern node


def check(shape_file: Path, stats: dict, case: str) -> None:
    """(1) Population: the shape's query on every mapped system (its own triples plus the hierarchies), against the pattern's members.
    (2) SHACL: validate one system under investigation (its case alone) with the shape, as a user would."""
    import time
    import pyshacl
    from rdflib import Graph, Namespace
    from airisp_files import ONTOLOGY
    onto = Graph()
    for f in ONTOLOGY:
        onto.parse(f)
    shapes = Graph().parse(shape_file)
    SH = Namespace("http://www.w3.org/ns/shacl#")
    query = str(next(shapes.objects(None, SH.select)))
    pre = "PREFIX airisp: <https://w3id.org/airisp#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> PREFIX skos: <http://www.w3.org/2004/02/skos/core#>\n"
    all_cases = Graph().parse(ROOT / "profile_kg/data/rdf_all/cases.nt")
    # the hierarchies the query walks (class and value hierarchy), shared by every system
    from rdflib import RDFS, SKOS
    hier = Graph()
    for p_ in (RDFS.subClassOf, SKOS.broader):
        for t_ in onto.triples((None, p_, None)):
            hier.add(t_)
    per_system: dict[str, Graph] = {}
    for s_, p_, o_ in all_cases:
        if "/system/" in str(s_):
            per_system.setdefault(str(s_).split("/system/")[1].split("/")[0], Graph()).add((s_, p_, o_))
    t = time.time()
    q = pre + query.replace("$this", "?this")
    hits = {sid for sid, g in sorted(per_system.items()) if len((g + hier).query(q))}
    members = set(stats["member_ids"])
    print(f"(1) population: {len(hits)} systems flagged in {time.time() - t:.0f} s; pattern members: {len(members)}; "
          f"same set: {hits == members}")
    for label, xs in (("flagged, not members", hits - members), ("members, not flagged", members - hits)):
        if xs:
            print(f"    {label}: {sorted(xs)}")
    # one system under investigation: its own triples only
    S = f"https://w3id.org/airisp/data/system/{case}"
    one = Graph()
    for s_, p_, o_ in all_cases:
        if str(s_).startswith((S, f"https://w3id.org/airisp/data/case/{case}")):
            one.add((s_, p_, o_))
    t = time.time()
    conforms, rg, text = pyshacl.validate(onto + one, shacl_graph=shapes, advanced=True)
    print(f"(2) SHACL on {case} alone ({len(one)} triples, {time.time() - t:.1f} s): conforms={conforms}")
    print("    " + "\n    ".join(l for l in text.splitlines() if l.strip().startswith(("Severity", "Focus", "Value", "Message"))))


def main() -> None:
    vocab, profiles, res = grouping()
    OUT.mkdir(parents=True, exist_ok=True)
    data = export_data(vocab, profiles, res, failure_node)
    if "--all" in ARGS:
        pats, shapes = render(data)
        (OUT / "patterns.ttl").write_text(pats, encoding="utf-8")
        (OUT / "shapes.ttl").write_text(shapes, encoding="utf-8")
        (OUT / "patterns_data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"wrote {OUT}/patterns.ttl, shapes.ttl and patterns_data.json: {len(data['groups'])} risk patterns, "
              f"{sum(g['spec'] for g in data['groups'])} specific (sh:Warning), the rest sh:Info")
        return
    pid, risk = ARGS["--pattern"], ARGS["--risk"]
    gi = next(i for i, g in enumerate(data["groups"]) if data["patterns"][g["p"]]["id"] == pid and g["r"] == risk)
    pats, shapes = render(data, [gi])
    f = OUT / f"{pid}_{risk}.shacl.ttl"
    f.write_text(shapes, encoding="utf-8")
    (OUT / f"{pid}_{risk}.pattern.ttl").write_text(pats, encoding="utf-8")
    print(f"wrote {f} and its pattern")
    if "--check" in ARGS:
        members = next(c["members"] for c in res["branches"][BRANCH[pid.split("-")[0]]]["candidates"] if c["id"] == pid)
        check(f, {"member_ids": members}, ARGS.get("--case", "aiid-1014"))


if __name__ == "__main__":
    main()
