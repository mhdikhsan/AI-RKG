from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from pyshacl import validate as shacl_validate
from rdflib import OWL, RDF, XSD, BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import SH

from scripts.common import TEST_DIR, BUILD, QUERIES, REPORTS, ROOT, load_config, log, provenance_line, write_text

KG = BUILD / "airisp-core-kg.ttl"


def hermit(owl_file: Path, option: str) -> subprocess.CompletedProcess:
    import owlready2
    jar = Path(owlready2.__file__).parent / "hermit"
    return subprocess.run(["java", "-Xmx2000M", "-cp", os.pathsep.join([str(jar), str(jar / "HermiT.jar")]),
                           "org.semanticweb.HermiT.cli.CommandLine", option, owl_file.as_uri()],
                          capture_output=True, text=True)


def owl_check(g: Graph) -> tuple[bool, list[str], str]:
    n_ind = len(set(g.subjects(RDF.type, OWL.NamedIndividual)))
    owl2 = Graph()
    for t in g:
        if t[2] != XSD.date and getattr(t[2], "datatype", None) != XSD.date:
            owl2.add(t)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "kg.owl"
        f.write_bytes(owl2.serialize(format="xml", encoding="utf-8"))
        k = hermit(f, "-k")
        if k.returncode != 0:
            if "InconsistentOntologyException" in k.stderr:
                return False, [], f"HermiT: inconsistent ontology ({n_ind} named individuals)"
            raise SystemExit(f"validate: HermiT failed: {k.stderr.strip()[:500]}")
        u = hermit(f, "-U")
        if u.returncode != 0:
            raise SystemExit(f"validate: HermiT -U failed: {u.stderr.strip()[:500]}")
        unsat = sorted(l.strip() for l in u.stdout.splitlines()[1:] if l.strip() and l.strip() != "owl:Nothing")
        return True, unsat, f"HermiT: {k.stdout.strip()}; {n_ind} named individuals"


def owl_self_test(g: Graph, ak: str) -> bool:
    probe = Graph()
    for t in g:
        probe.add(t)
    lvl = next(iter(g.subject_objects(URIRef(ak + "level"))), None)
    if lvl is None:
        return True
    probe.add((lvl[0], URIRef(ak + "level"), Literal(int(lvl[1]) + 100, datatype=XSD.integer)))
    return not owl_check(probe)[0]


def closure(g: Graph, node, out: Graph) -> Graph:
    for p, o in g.predicate_objects(node):
        out.add((node, p, o))
        if isinstance(o, BNode) or (p == SH.prefixes and (o, None, None) not in out):
            closure(g, o, out)
    return out


def split_shapes(shapes: Graph, detect: URIRef) -> tuple[Graph, Graph]:
    only = closure(shapes, detect, Graph())
    rest = Graph()
    for t in shapes:
        rest.add(t)
    rest.remove((detect, SH.targetClass, None))
    return rest, only


def detect_job(data_nt: str, shapes_ttl: str, pattern_type: str, keep: list[str]) -> list[tuple]:
    g = Graph().parse(data=data_nt, format="nt")
    keep_set = {URIRef(k) for k in keep}
    for m in list(g.subjects(RDF.type, URIRef(pattern_type))):
        if m not in keep_set:
            g.remove((m, RDF.type, URIRef(pattern_type)))
    _, res, _ = shacl_validate(g, shacl_graph=Graph().parse(data=shapes_ttl, format="turtle"), inference="none",
                               advanced=True, allow_warnings=True)
    if not isinstance(res, Graph):
        raise SystemExit(f"validate: SHACL engine failed: {res}")
    return [(str(res.value(r, SH.resultSeverity)), str(res.value(r, SH.resultMessage) or ""),
             str(res.value(r, SH.focusNode)), str(res.value(r, SH.value)))
            for r in res.subjects(RDF.type, SH.ValidationResult)]


def run_shacl(data: Graph, shapes: Graph, ak: str) -> list[tuple]:
    detect = URIRef(ak + "PatternDetectionShape")
    if (detect, None, None) not in shapes:
        return detect_job(data.serialize(format="nt"), shapes.serialize(format="turtle"), ak + "RiskPattern", [])
    rest, only = split_shapes(shapes, detect)
    nt = data.serialize(format="nt")
    out = detect_job(nt, rest.serialize(format="turtle"), ak + "RiskPattern",
                     [str(m) for m in data.subjects(RDF.type, URIRef(ak + "RiskPattern"))])
    patterns = sorted(str(m) for m in data.subjects(RDF.type, URIRef(ak + "RiskPattern")))
    if not patterns:
        return out
    n = max(1, min(len(patterns), (os.cpu_count() or 2) - 1))
    chunks = [patterns[i::n] for i in range(n)]
    only_ttl = only.serialize(format="turtle")
    if n == 1:
        found = [detect_job(nt, only_ttl, ak + "RiskPattern", chunks[0])]
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=n) as pool:
            found = list(pool.map(detect_job, [nt] * n, [only_ttl] * n, [ak + "RiskPattern"] * n, chunks))
    return out + [r for part in found for r in part]


# main
def main() -> None:
    cfg = load_config()
    base, ak = cfg["base_iri"], cfg["ak_namespace"]
    errors, warnings, L = [], [], ["# Validation report", "", provenance_line(), ""]

    # 1 parse
    try:
        g = Graph().parse(KG, format="turtle")
        L += [f"## 1. Parse\n\nPASS: `build/airisp-core-kg.ttl` parses, {len(g)} triples.", ""]
    except Exception as e: 
        raise SystemExit(f"validate: merged graph does not parse: {e}")

    # 2 OWL consistency
    consistent, unsat, note = owl_check(g)
    if not consistent:
        errors.append(f"OWL: inconsistent ({note})")
    if unsat:
        errors.append(f"OWL: unsatisfiable classes {unsat}")
    self_test = owl_self_test(g, ak)
    if not self_test:
        errors.append("OWL self-test: a planted contradiction was NOT detected - the OWL check is not trustworthy")
    L += ["## 2. OWL consistency (HermiT, bundled with owlready2 0.51)", "",
          f"{'PASS' if consistent and not unsat else 'FAIL'}: consistent={consistent}, unsatisfiable classes={unsat or 'none'} ({note}).",
          "Statements with `xsd:date` are left out of this check: the datatype is not in OWL 2, and HermiT stops on it.",
          f"Self-test (planted contradiction: a second `airisp:level` on an `airisp:AutonomyLevel`): "
          f"{'detected - check is effective' if self_test else '**NOT detected**'}.", ""]

    # SHACL integrity and pattern detection
    shapes_rel = cfg["ontology"].get("shapes")
    if not shapes_rel:
        raise SystemExit("validate: config/pipeline.yaml has no ontology.shapes (path of the SHACL shapes file)")
    shapes_text = (ROOT / shapes_rel).read_text(encoding="utf-8").replace("__BASE_IRI__", base)
    shapes = Graph().parse(data=shapes_text, format="turtle")
    test_file = TEST_DIR / "authored_test_data.ttl"  # authored example workflows tested here
    test_g = Graph().parse(test_file, format="turtle") if test_file.exists() else Graph()
    examples_rel = cfg["ontology"].get("examples")  # example file is test data
    if examples_rel and (ROOT / examples_rel).exists():
        test_g.parse(ROOT / examples_rel, format="turtle")
    by_sev, by_msg, detections = Counter(), Counter(), []
    for sev, msg, focus, value in run_shacl(g + test_g, shapes, ak):
        sev = sev.split("#")[-1]
        by_sev[sev] += 1
        if sev == "Info":   # risk-pattern detection
            at = re.search(r"manifests at (\S+?)\.?$", msg)  # element where risk is located
            detections.append({"workflow": focus, "pattern": value, "location": at.group(1) if at else "", "message": msg})
            continue
        by_msg[(sev, msg)] += 1
    for (sev, msg), n in sorted(by_msg.items()):
        (errors if sev == "Violation" else warnings).append(f"SHACL {sev}: {msg} ({n})")
    L += [f"## 3. SHACL (`{shapes_rel}`)", "",
          f"Run on the KG plus `build/test/authored_test_data.ttl`"
          f"{f' and `{examples_rel}`' if examples_rel else ''} ({len(test_g)} triples: authored example workflows, "
          f"not part of the KG, used to test pattern detection).", "",
          f"{'PASS' if not by_sev.get('Violation') else 'FAIL'}: {by_sev.get('Violation', 0)} violations, "
          f"{by_sev.get('Warning', 0)} warnings.", "", "| Severity | Message | Count |", "|---|---|---|"]
    L += [f"| {s} | {m} | {n} |" for (s, m), n in sorted(by_msg.items())] or ["| — | none | 0 |"]
    detections.sort(key=lambda d: (d["workflow"], d["pattern"], d["message"]))
    short = lambda s: s.replace(ak, "airisp:").replace(base, "")
    L += ["", f"### Risk-pattern detections (`sh:Info`, not counted as errors or warnings): {len(detections)}", ""]
    if detections:
        L += ["| Workflow | Pattern | Message |", "|---|---|---|"]
        L += [f"| `{short(d['workflow'])}` | `{short(d['pattern'])}` | {short(d['message'])} |" for d in detections]
    L.append("")

    # 4 competency queries
    expected_path = QUERIES / "expected.json"
    expected = json.loads(expected_path.read_text(encoding="utf-8")) if expected_path.exists() else {}
    cq = sorted((QUERIES / "catalogue").glob("*.rq"))
    L += ["## 4. Competency queries (`queries/catalogue/*.rq`)", ""]
    if not cq:
        warnings.append("no competency queries yet (queries/catalogue/*.rq, queries/expected.json)")
        L += ["Not run: no `queries/catalogue/*.rq` yet (see `queries/README.md`).", ""]
    else:
        L += ["| Query | Rows | Expected | Result |", "|---|---|---|---|"]
        for q in cq:
            n = len(list(g.query(q.read_text(encoding="utf-8"))))
            exp = expected.get(q.name)
            ok = exp is None or n == exp
            if not ok:
                errors.append(f"query {q.name}: {n} rows, expected {exp}")
            L.append(f"| `{q.name}` | {n} | {exp if exp is not None else '—'} | {'PASS' if ok else 'FAIL'}"
                     f"{' (not checked)' if exp is None else ''} |")
        L.append("")

    # 5 dangling IRIs
    subjects = set(g.subjects())
    dangling = sorted({str(o) for o in g.objects() if isinstance(o, URIRef)
                       and (str(o).startswith(ak) or str(o).startswith(base)) and o not in subjects})
    if dangling:
        errors.append(f"dangling IRIs: {len(dangling)}")
    L += ["## 5. Dangling IRIs", "",
          f"{'PASS' if not dangling else 'FAIL'}: {len(dangling)} object IRIs in `{ak}` or `{base}` that are never a subject."]
    L += [f"- `{d}`" for d in dangling[:50]] + [""]

    # Reused-vocabulary IRI check 
    clone = ROOT / "sources" / "_clones" / "dpv"
    vocab_ns = ("https://w3id.org/dpv",)
    used = sorted({str(o) for o in g.objects() if isinstance(o, URIRef) and str(o).startswith(vocab_ns)})
    L += ["## Reused vocabulary IRIs (existence check)", ""]
    files = [clone / f for f in cfg["sources"]["dpv"]["files"]]
    if all(f.exists() for f in files):
        vocab = Graph()
        for f in files:
            vocab.parse(f)
        known = set(vocab.subjects())
        missing = [i for i in used if URIRef(i) not in known]
        for i in missing:
            warnings.append(f"IRI not found in the fetched vocabularies: {i}")
        L += [f"{len(used) - len(missing)} of {len(used)} IRIs found in: "
              + ", ".join(f"`{f.relative_to(ROOT).as_posix()}`" for f in files) + "."]
        L += [f"- not found: `{i}`" for i in missing] + [""]
    else:
        warnings.append("reused vocabularies not fetched (run fetch): their IRIs are unverified")
        L += ["Vocabularies not available; unverified: " + ", ".join(f"`{i}`" for i in used), ""]

    # summary
    L[3:3] = ["## Summary", "", f"**{'PASS' if not errors else 'FAIL'}** — {len(errors)} errors, {len(warnings)} warnings.", ""]
    L += ["## Errors", ""] + ([f"- {e}" for e in errors] or ["none"]) + ["", "## Warnings", ""] + \
         ([f"- {w}" for w in warnings] or ["none"])
    write_text(REPORTS / "validation.md", "\n".join(L) + "\n")
    for e in errors:
        log(f"  ERROR: {e}")
    for w in warnings:
        log(f"  warning: {w}")
    if errors:
        raise SystemExit(f"validate: {len(errors)} errors (see build/reports/validation.md)")
    log(f"  validation PASS ({len(warnings)} warnings) -> build/reports/validation.md")


if __name__ == "__main__":
    main()
