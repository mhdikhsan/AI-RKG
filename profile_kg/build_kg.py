"""Build AIRISP-KG from the profile_kg outputs: one graph with the ontology layer, the cases and the risk patterns.

This pipeline is separate from the repository's main build (scripts/, `make`); it reads only profile_kg's own
inputs and outputs. Run the earlier steps first (docs/kg_construction.md):

  .venv/bin/python -I profile_kg/flatten.py && .venv/bin/python -I profile_kg/map.py
  .venv/bin/python -I profile_kg/pattern_shapes.py --all
  .venv/bin/python -I profile_kg/build_kg.py [--validate]

Output in profile_kg/data/kg/:
  airisp-kg.nt     the KG: ontology layer + cases + risk patterns, sorted N-Triples (byte-identical between runs)
  instances.nt     the cases and patterns only, without the ontology layer
  stats.md         triples per part, instances per class, checks
  MANIFEST.json    SHA-256 of every input and output
--sample=N [--seed=S] (alone, without the build; seconds to minutes per shape) checks N randomly chosen pattern shapes (data/pattern_shapes/shapes.ttl): each shape's query
runs once over the cases and the hierarchies; the systems found must be the pattern's support (airisp:support) and
include every system whose finding the pattern derives from (prov:wasDerivedFrom). Result in sample_check.md.
--validate also runs the integrity shapes (AIRISP's, without PatternDetectionShape, + the extension's) on the KG.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from rdflib import OWL, RDF, Graph, URIRef

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "profile_kg"
O = P / "ontology"
OUT = P / "data/kg"
A = "https://w3id.org/airisp#"
DATA = "https://w3id.org/airisp/data/"

sys.path.insert(0, str(P))
from airisp_files import BEAM_ALIGNMENT, ONTOLOGY as AIRISP_ONTOLOGY, SHAPES as AIRISP_SHAPES  # noqa: E402

ONTOLOGY = AIRISP_ONTOLOGY + [BEAM_ALIGNMENT]        # the repository's AIRISP (ontology/new_design/)
SHAPES = [AIRISP_SHAPES]
PATTERN_SHAPES = P / "data/pattern_shapes/shapes.ttl"
INSTANCES = {"cases": P / "data/rdf_all/cases.nt", "patterns": P / "data/pattern_shapes/patterns.ttl"}


def sha(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def nt(g: Graph) -> str:
    lines = {l for l in g.serialize(format="nt", encoding="utf-8").decode("utf-8").splitlines() if l.strip()}
    return "\n".join(sorted(lines)) + "\n"


def load(f: Path) -> Graph:
    return Graph().parse(f, format="nt" if f.suffix == ".nt" else "turtle")


def main(argv: list[str]) -> None:
    opts = dict(a.split("=", 1) for a in argv if "=" in a)
    if "--sample" in opts:                           # check only, no build
        res = sample_check(int(opts["--sample"]), int(opts.get("--seed", 1)))
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "sample_check.md").write_text("\n".join(res) + "\n", encoding="utf-8")
        return
    missing = [f for f in ONTOLOGY + list(INSTANCES.values()) if not f.exists()]
    if missing:
        sys.exit("build_kg: missing " + ", ".join(str(f.relative_to(ROOT)) for f in missing)
                 + " - run the earlier profile_kg steps first (docs/kg_construction.md)")
    from rdflib.compare import to_canonical_graph
    onto = Graph()
    for f in ONTOLOGY:
        onto.parse(f, format="turtle")
    canon = Graph()                                  # blank nodes (OWL restrictions) get stable ids
    for t in to_canonical_graph(onto):
        canon.add(t)
    onto = canon
    parts = {k: load(f) for k, f in INSTANCES.items()}
    inst = Graph()
    for g in parts.values():
        inst += g
    kg = onto + inst
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "airisp-kg.nt").write_text(nt(kg), encoding="utf-8")
    (OUT / "instances.nt").write_text(nt(inst), encoding="utf-8")

    # checks: every IRI in the AIRISP or data namespace that is used as an object is also described
    subjects = set(kg.subjects())
    dangling = sorted({str(o) for o in kg.objects() if isinstance(o, URIRef)
                       and str(o).startswith((A, DATA, "https://w3id.org/airisp/risk/")) and o not in subjects})
    classes = Counter(str(o).replace(A, "airisp:") for s, o in inst.subject_objects(RDF.type)
                      if o != OWL.NamedIndividual)
    lines = ["# AIRISP-KG (profile_kg)", "",
             "| Part | Triples |", "|---|---|",
             f"| ontology layer ({', '.join(f.name for f in ONTOLOGY)}) | {len(onto)} |"]
    lines += [f"| {k} (`{f.relative_to(ROOT)}`) | {len(parts[k])} |" for k, f in INSTANCES.items()]
    lines += [f"| **KG** (`airisp-kg.nt`) | **{len(kg)}** |", "",
              f"Dangling IRIs (used as object in the AIRISP, risk or data namespace, never described): {len(dangling)}", ""]
    lines += [f"- `{d}`" for d in dangling[:30]]
    lines += ["", "## Instances per class", "", "| Class | Instances |", "|---|---|"]
    lines += [f"| {c} | {n} |" for c, n in sorted(classes.items(), key=lambda x: (-x[1], x[0]))]

    if "--validate" in argv:
        import pyshacl
        shapes = Graph()
        for f in SHAPES:
            shapes.parse(f, format="turtle")
        # AIRISP's PatternDetectionShape matches every RiskPattern in the data against every workflow (12,064 x
        # 2,497): left out; the patterns are checked by their own shapes (pattern_shapes.py --check, select_shapes)
        detect = URIRef(A + "PatternDetectionShape")
        drop = [detect]
        while drop:
            n = drop.pop()
            for p_, o in list(shapes.predicate_objects(n)):
                shapes.remove((n, p_, o))
                if not isinstance(o, URIRef):
                    drop.append(o)
        conforms, rg, _ = pyshacl.validate(kg, shacl_graph=shapes, advanced=True, allow_warnings=True)
        sev = Counter(str(o).split("#")[-1] for o in rg.objects(None, URIRef("http://www.w3.org/ns/shacl#resultSeverity")))
        lines += ["", "## SHACL", "", f"Shapes: {', '.join(f.name for f in SHAPES)}. Conforms: {conforms}; results: "
                  + (", ".join(f"{k} {v}" for k, v in sorted(sev.items())) or "none")
                  + ". Integrity shapes only: AIRISP's PatternDetectionShape is left out (pattern detection is step 4)."]
    (OUT / "stats.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = {"inputs": {str(f.relative_to(ROOT)): sha(f) for f in ONTOLOGY + list(INSTANCES.values())},
                "outputs": {f: sha(OUT / f) for f in ("airisp-kg.nt", "instances.nt")},
                "triples": {"ontology": len(onto), **{k: len(g) for k, g in parts.items()}, "kg": len(kg)}}
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}/airisp-kg.nt: {len(kg)} triples (ontology {len(onto)}, "
          + ", ".join(f"{k} {len(g)}" for k, g in parts.items()) + f"); dangling IRIs: {len(dangling)}")


def sample_check(n: int, seed: int) -> list[str]:
    """Check n random pattern shapes, fast: each shape's query runs on each system's own triples plus the class and
    value hierarchies. The systems it finds must be the pattern's support (airisp:support) and include every system
    its evidence (prov:wasDerivedFrom) comes from. Reads only the chosen shapes and patterns from the files."""
    import random
    import re
    import time
    from rdflib import RDFS, SKOS, Namespace
    SH = Namespace("http://www.w3.org/ns/shacl#")
    PROV = Namespace("http://www.w3.org/ns/prov#")
    text = PATTERN_SHAPES.read_text(encoding="utf-8")
    head, *blocks = re.split(r"\n(?=rps:\S+ a sh:NodeShape ;)", text)
    head = head.split("\nrps:prefixes")[0]
    chosen = random.Random(seed).sample(range(len(blocks)), n)
    hier = Graph()                                   # the class and value hierarchies the queries walk
    for f in ONTOLOGY:
        for t in Graph().parse(f, format="turtle"):
            if t[1] in (RDFS.subClassOf, SKOS.broader):
                hier.add(t)
    per_system: dict[str, Graph] = {}                # each system's own triples
    for t in load(INSTANCES["cases"]):
        if "/system/" in str(t[0]):
            per_system.setdefault(str(t[0]).split("/system/")[1].split("/")[0], Graph()).add(t)
    ht = list(hier)
    views = {}
    for sid, g in per_system.items():
        g.addN((s_, p_, o_, g) for s_, p_, o_ in ht)
        views[sid] = g
    ptext = INSTANCES["patterns"].read_text(encoding="utf-8")
    pre = ("PREFIX airisp: <https://w3id.org/airisp#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
           "PREFIX skos: <http://www.w3.org/2004/02/skos/core#>\n")
    lines = ["# Sample check of pattern shapes", "",
             f"{n} of {len(blocks)} shapes, chosen with seed {seed}. Each shape's query runs on each of the "
             f"{len(per_system)} systems (its own triples plus the class and value hierarchies).", "",
             "| Shape | Severity | Found | Support | Evidence systems found | Time | Result |", "|---|---|---|---|---|---|---|"]
    ok_all = True
    for i in sorted(chosen):
        g = Graph().parse(data=head + "\n" + blocks[i], format="turtle")
        sh_ = next(g.subjects(RDF.type, SH.NodeShape))
        pattern = str(g.value(sh_, URIRef("http://purl.org/dc/terms/source")))
        query = str(next(g.objects(g.value(sh_, SH.sparql), SH.select)))
        m = re.search(r"^<" + re.escape(pattern) + r"> a airisp:RiskPattern ;.*?\.$", ptext, re.S | re.M)
        support = int(re.search(r"airisp:support (\d+)", m.group(0)).group(1))
        evidence = set(re.findall(r"/case/([^/>]+)/finding/", m.group(0)))
        t = time.time()
        q = pre + query.replace("$this", "?this")
        found = {sid for sid, v in views.items() if len(v.query(q))}
        ok = len(found) == support and evidence <= found
        ok_all &= ok
        sev = str(g.value(sh_, SH.severity)).split("#")[-1]
        lines.append(f"| `{str(sh_).split('/')[-1]}` | {sev} | {len(found)} | {support} | "
                     f"{len(evidence & found)} of {len(evidence)} | {time.time() - t:.1f} s | {'PASS' if ok else 'FAIL'} |")
        print(lines[-1], flush=True)
    lines += ["", f"**{'PASS' if ok_all else 'FAIL'}**"]
    return lines


if __name__ == "__main__":
    main(sys.argv[1:])
