"""Choose which risk-pattern shapes to run, by the patterns' statistics: the filters of the patterns page.

Every shape in data/pattern_shapes/shapes.ttl links to its airisp:RiskPattern (dct:source) in patterns.ttl, which
carries the statistics. One SPARQL query over the patterns selects the RiskPatterns; their shapes (and the shared
sh:prefixes declaration) are written to a new shapes file, which any SHACL-SPARQL engine can run.

  .venv/bin/python -I profile_kg/select_shapes.py [filters] [--out=FILE] [--validate=DATA.ttl ...]

Filters (all optional, combined with AND):
  --specific           lift >= 3 and at least 3 incidents name the risk (the page's "specific risks")
  --kind=K             architecture | application | combination (several: comma-separated)
  --min-support=N      at least N incidents contain the pattern (the page's "minimum incidents")
  --min-reporting=N    at least N of them name the risk
  --min-lift=X         lift at least X
  --risk=ID,...        only these risks (catalogue ids, e.g. atlas-nonconsensual-use)
  --catalogue=C,...    only risks of these catalogues: ibm, mit, owasp (the risk's dct:source)
--validate runs the selected shapes with pySHACL on the given data (plus the AIRISP ontology) and prints the warnings.
--query prints the selection query; --deactivate-query the SPARQL UPDATE that deactivates the other shapes in a store.

The same query can deactivate shapes in place (e.g. in a triple store): see sparql_deactivate() below.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from rdflib import Graph, Namespace, URIRef

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "profile_kg"))
D = ROOT / "profile_kg/data/pattern_shapes"
O = ROOT / "profile_kg/ontology"
SH = Namespace("http://www.w3.org/ns/shacl#")
DCT = Namespace("http://purl.org/dc/terms/")
CATALOGUE = {"ibm": "https://www.ibm.com/docs/en/watsonx/saas?topic=ai-risk-atlas", "mit": "https://airisk.mit.edu/",
             "owasp": "https://owasp.org/www-project-top-10-for-large-language-model-applications/"}  # dct:source of a risk
KIND = {  # derived from what the pattern requires, so it needs no extra property
    "architecture": "FILTER (EXISTS { ?p airisp:requiresContext/a airisp:ArchitecturalContext } && "
                    "NOT EXISTS { ?p airisp:requiresContext ?v . FILTER NOT EXISTS { ?v a airisp:ArchitecturalContext } })",
    "application": "FILTER NOT EXISTS { ?p airisp:requiresContext/a airisp:ArchitecturalContext }",
    "combination": "FILTER (EXISTS { ?p airisp:requiresContext/a airisp:ArchitecturalContext } && "
                   "EXISTS { ?p airisp:requiresContext ?v . FILTER NOT EXISTS { ?v a airisp:ArchitecturalContext } })",
}


def conditions(args: dict) -> list[str]:
    """SPARQL patterns on ?p (a RiskPattern) for the filters."""
    w = ["?p a airisp:RiskPattern ; airisp:support ?s ; airisp:lift ?lift ; airisp:indicatesRisk ?risk .",
         "{ SELECT ?p (COUNT(?f) AS ?k) WHERE { ?p prov:wasDerivedFrom ?f } GROUP BY ?p }"]   # k: incidents naming the risk
    if "--specific" in args:
        w.append("FILTER (?lift >= 3 && ?k >= 3)")
    if "--kind" in args:
        w.append("{ " + " } UNION { ".join("?p a airisp:RiskPattern . " + KIND[k] for k in args["--kind"].split(",")) + " }")
    if "--min-support" in args:
        w.append(f"FILTER (?s >= {int(args['--min-support'])})")
    if "--min-reporting" in args:
        w.append(f"FILTER (?k >= {int(args['--min-reporting'])})")
    if "--min-lift" in args:
        w.append(f"FILTER (?lift >= {float(args['--min-lift'])})")
    ids = [x for x in args.get("--risk", "").split(",") if x]
    if ids:
        w.append("FILTER (" + " || ".join(f'STRENDS(STR(?risk), "/{i}")' for i in ids) + ")")
    cats = [CATALOGUE[c] for c in args.get("--catalogue", "").split(",") if c]
    if cats:
        w.append("?risk dct:source ?catalogue . VALUES ?catalogue { " + " ".join(f"<{c}>" for c in cats) + " }")
    return w


PREFIXES = ("PREFIX airisp: <https://w3id.org/airisp#>\nPREFIX prov: <http://www.w3.org/ns/prov#>\n"
            "PREFIX sh: <http://www.w3.org/ns/shacl#>\nPREFIX dct: <http://purl.org/dc/terms/>\n")


def selection_query(args: dict) -> str:
    """SELECT ?p: the RiskPatterns that pass the filters."""
    return PREFIXES + "SELECT DISTINCT ?p WHERE {\n  " + "\n  ".join(conditions(args)) + "\n}"


def sparql_deactivate(args: dict) -> str:
    """The same selection as a SPARQL UPDATE that switches off every other shape (sh:deactivated true), for
    patterns and shapes loaded into one store, e.g. GraphDB."""
    return (PREFIXES + "INSERT { ?shape sh:deactivated true } WHERE {\n  ?shape a sh:NodeShape ; dct:source ?p .\n"
            "  FILTER NOT EXISTS {\n    " + "\n    ".join(conditions(args)) + "\n  }\n}")


def select(args: dict) -> tuple[Graph, int]:
    patterns = Graph().parse(D / "patterns.ttl")
    shapes = Graph().parse(D / "shapes.ttl")
    chosen = {row.p for row in patterns.query(selection_query(args))}
    out = Graph()
    for prefix, ns in shapes.namespaces():
        out.bind(prefix, ns)

    def copy(node):  # the shape with its blank nodes (sh:sparql, sh:declare)
        for t in shapes.triples((node, None, None)):
            out.add(t)
            if not isinstance(t[2], URIRef) and t[2] is not None and (t[2], None, None) in shapes:
                copy(t[2])

    for shape, pat in sorted(shapes.subject_objects(DCT.source)):
        if pat in chosen:
            copy(shape)
    copy(URIRef("https://w3id.org/airisp/data/pattern-shape/prefixes"))
    return out, len(chosen)


def validate(shapes: Graph, data_files: list[str]) -> None:
    import pyshacl
    onto = Graph()
    from airisp_files import ONTOLOGY
    for f in ONTOLOGY:
        onto.parse(f)
    data = Graph()
    for f in data_files:
        data.parse(f)
    t = time.time()
    _, rg, _ = pyshacl.validate(onto + data, shacl_graph=shapes, advanced=True, allow_warnings=True)
    q = """PREFIX sh: <http://www.w3.org/ns/shacl#>
           SELECT ?focus ?sev ?msg WHERE { ?r a sh:ValidationResult ; sh:focusNode ?focus ; sh:resultSeverity ?sev ;
           sh:resultMessage ?msg } ORDER BY ?focus ?sev ?msg"""
    rows = list(rg.query(q))
    print(f"validated {len(data)} triples with {len(set(shapes.subjects(SH.targetClass, None)))} shapes in "
          f"{time.time() - t:.0f} s: {len(rows)} results")
    for r in rows:
        print(f"  {str(r.focus).rsplit('/', 1)[-1]}  {str(r.sev).split('#')[-1]}  {r.msg}")


def main(argv: list[str]) -> None:
    args = dict(a.split("=", 1) if "=" in a else (a, "1") for a in argv if not a.startswith("--validate"))
    if "--query" in args:
        print(selection_query(args))
        return
    if "--deactivate-query" in args:
        print(sparql_deactivate(args))
        return
    shapes, n = select(args)
    out = Path(args.get("--out", D / "selected.shacl.ttl"))
    shapes.serialize(out, format="turtle")
    print(f"selected {n} risk patterns; wrote their shapes to {out}")
    data = [a.split("=", 1)[1] for a in argv if a.startswith("--validate=")]
    if data:
        validate(shapes, data)


if __name__ == "__main__":
    main(sys.argv[1:])
