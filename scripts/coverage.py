from __future__ import annotations
from collections import Counter, defaultdict
from rdflib import RDF, Graph, Namespace, URIRef
from rdflib.namespace import SKOS

from scripts.common import STG_RISKS, BUILD, REPORTS, STAGING, load_config, log, provenance_line, read_csv, write_csv, write_text
from scripts.patterns import PATTERNS, patterns_by_risk


def main() -> None:
    cfg = load_config()
    kg = BUILD / "airisp-core-kg.ttl"
    if not kg.exists():
        log("coverage: build/airisp-core-kg.ttl missing")
        return
    if not PATTERNS.exists():
        raise SystemExit("coverage: build/risk-patterns.ttl missing")
    ak, base = cfg["ak_namespace"], cfg["base_iri"]
    AK = Namespace(ak)
    g = Graph().parse(kg)
    short = lambda s: "airisp:" + str(s)[len(ak):] if str(s).startswith(ak) else str(s)[len(base):]
    name = lambda s: str(g.value(s, AK.name) or short(s))

    catalogue = {URIRef(r["iri"]): r["catalogue"] for r in read_csv(STG_RISKS / "risks.csv")}
    risks = sorted(set(g.subjects(RDF.type, AK.Risk)), key=lambda s: (catalogue.get(s, "authored"), str(s)))
    near = defaultdict(set)
    for p in (SKOS.exactMatch, SKOS.closeMatch):
        for s, o in g.subject_objects(p):
            if s in catalogue or o in catalogue:
                near[s].add(o)
                near[o].add(s)
    narrower = defaultdict(set)  # broader risk to narrower risks
    for s, o in g.subject_objects(SKOS.broadMatch):
        narrower[o].add(s)
    for s, o in g.subject_objects(SKOS.narrowMatch):
        narrower[s].add(o)
    by_risk = patterns_by_risk()
    patterns_of = lambda r: by_risk.get(str(r).rsplit("/", 1)[1], set())
    patterns_via = lambda rs: set().union(*(patterns_of(n) for n in rs)) if rs else set()

    rows = []
    for r in risks:
        direct = patterns_of(r)
        via = patterns_via(near.get(r)) - direct
        down = patterns_via(narrower.get(r)) - direct - via
        mitig = set(g.subjects(AK.mitigates, r))
        rows.append({"risk": short(r), "name": name(r), "catalogue": catalogue.get(r, "authored"),
                     "pattern_coverage": "direct" if direct else "via exact/close match" if via
                     else "via narrower risk" if down else "none",
                     "patterns": len(direct | via | down),
                     "mitigations": len(mitig)})

    total = Counter(x["catalogue"] for x in rows)
    with_pattern = Counter(x["catalogue"] for x in rows if x["pattern_coverage"] != "none")
    with_mit = Counter(x["catalogue"] for x in rows if x["mitigations"])
    cats = [c for c in ["authored", "ibm", "mit", "owasp"] if total[c]] + sorted(set(total) - {"authored", "ibm", "mit", "owasp"})
    L = ["# Risk coverage: risk patterns and mitigations", "", provenance_line(), "",
         "Nothing here is asserted in the graph. *Pattern* = at least one risk pattern of the KG of the paper (`build/risk-patterns.ttl`) indicates the risk, or a risk "
         "linked to it by `skos:exactMatch`/`skos:closeMatch`, or a narrower risk (`skos:broadMatch`). *Mitigation* = at least one `airisp:mitigates` link. "
         "Machine-readable: `build/reports/coverage.csv`.", "",
         "## Summary per catalogue", "", "| Catalogue | Risks | With a risk pattern | With a mitigation |", "|---|---|---|---|"]
    L += [f"| {c} | {total[c]} | {with_pattern[c]} | {with_mit[c]} |" for c in cats]
    L += [f"| **all** | {sum(total.values())} | {sum(with_pattern.values())} | {sum(with_mit.values())} |", "",
          "## Risks with a pattern or a mitigation", "",
          "| Risk | Catalogue | Pattern coverage | Patterns | Mitigations |", "|---|---|---|---|---|"]
    L += [f"| {x['name']} (`{x['risk']}`) | {x['catalogue']} | {x['pattern_coverage']} | {x['patterns']} | {x['mitigations']} |"
          for x in rows if x["pattern_coverage"] != "none" or x["mitigations"]]
    L += ["", f"Risks with neither: {sum(1 for x in rows if x['pattern_coverage'] == 'none' and not x['mitigations'])} "
          "(listed in `coverage.csv`)."]
    write_text(REPORTS / "coverage.md", "\n".join(L) + "\n")
    write_csv(REPORTS / "coverage.csv", ["risk", "name", "catalogue", "pattern_coverage", "patterns", "mitigations"], rows)
    log(f"  coverage: {sum(with_pattern.values())} of {len(rows)} risks have a pattern, {sum(with_mit.values())} a mitigation")


if __name__ == "__main__":
    main()
