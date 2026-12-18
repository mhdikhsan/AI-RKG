"""Map flattened profile tables to RDF with RML (Morph-KGC), then validate with SHACL.

  .venv/bin/python -I profile_kg/flatten.py [--subset]
  .venv/bin/python -I profile_kg/map.py [--subset] [--no-validate]

Reads profile_kg/data/rdf_{subset,all}/tables/, writes cases.nt (sorted, deterministic) and cases.ttl next to
it, and a validation report: SHACL with AIRISP (ontology/new_design/) and its shapes.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import morph_kgc
import pyshacl
from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]
O = ROOT / "profile_kg/ontology"
MAPPING = ROOT / "profile_kg/mappings/profiles.rml.ttl"
sys.path.insert(0, str(ROOT / "profile_kg"))
from airisp_files import ONTOLOGY, SHAPES  # noqa: E402
PREFIXES = {"airisp": "https://w3id.org/airisp#", "beam": "http://w3id.org/beam/core#", "prov": "http://www.w3.org/ns/prov#",
            "dct": "http://purl.org/dc/terms/", "case": "https://w3id.org/airisp/data/case/",
            "sys": "https://w3id.org/airisp/data/system/", "risk": "https://w3id.org/airisp/risk/"}


def materialize(tables: Path) -> Graph:
    with tempfile.TemporaryDirectory() as tmp:
        m = Path(tmp) / "profiles.rml.ttl"
        m.write_text(MAPPING.read_text(encoding="utf-8").replace('"TABLES/', f'"{tables.as_posix()}/'), encoding="utf-8")
        cfg = ("[CONFIGURATION]\nlogging_level=ERROR\nna_values=,\nnumber_of_processes=1\n"
               f"[profiles]\nmappings={m.as_posix()}\n")
        return morph_kgc.materialize(cfg)


def validate(data: Graph, out: Path) -> bool:
    g = Graph()
    for f in ONTOLOGY:
        g.parse(f)
    g += data
    shapes = Graph().parse(SHAPES)
    conforms, rg, _ = pyshacl.validate(g, shacl_graph=shapes, advanced=True, allow_infos=True)
    q = """PREFIX sh: <http://www.w3.org/ns/shacl#>
           SELECT ?sev ?focus ?msg WHERE { ?r a sh:ValidationResult ; sh:resultSeverity ?sev ;
                                           sh:focusNode ?focus ; sh:resultMessage ?msg } ORDER BY ?sev ?focus"""
    rows = [r for r in rg.query(q) if not str(r.sev).endswith("Info")]
    lines = [f"conforms: {conforms}; violations or warnings: {len(rows)}"]
    lines += [f"{str(r.sev).split('#')[-1]}\t{r.focus}\t{r.msg}" for r in rows]
    (out / "validation.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0])
    for line in lines[1:11]:
        print("  " + line)
    return conforms


def main(argv: list[str]) -> int:
    run = ROOT / ("profile_kg/data/rdf_subset" if "--subset" in argv else "profile_kg/data/rdf_all")
    g = materialize(run / "tables")
    for p, ns in PREFIXES.items():
        g.bind(p, ns)
    nt = sorted(line for line in g.serialize(format="nt", encoding="utf-8").decode("utf-8").splitlines() if line.strip())
    (run / "cases.nt").write_text("\n".join(nt) + "\n", encoding="utf-8")
    g.serialize(run / "cases.ttl", format="turtle")
    print(f"wrote {run}/cases.nt and cases.ttl: {len(g)} triples")
    if "--no-validate" in argv:
        return 0
    return 0 if validate(g, run) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
