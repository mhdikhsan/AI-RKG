from __future__ import annotations

import json
import shutil
from collections import Counter

from rdflib import OWL, RDF, RDFS, Graph, Namespace, URIRef
from rdflib.namespace import SKOS

from scripts.common import STG_RISKS, STG_CROSSWALKS, STG_MITIGATIONS, BUILD, REPORTS, ROOT, STAGING, load_config, log, provenance_line, read_csv, write_text

LLM_OUT = ROOT / "profile_kg" / "llm_mitigation" / "output"
RULES_OUT = ROOT / "profile_kg" / "llm_motif" / "output" / "rules"
MATCH = [SKOS.exactMatch, SKOS.closeMatch, SKOS.relatedMatch, SKOS.broadMatch, SKOS.narrowMatch]


def table(header: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + \
           ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def main() -> None:
    cfg = load_config()
    kg = BUILD / "airisp-core-kg.ttl"
    if not kg.exists():
        log("report: build/airisp-core-kg.ttl missing")
        return
    base, ak = cfg["base_iri"], cfg["ak_namespace"]
    AK = Namespace(ak)
    g = Graph().parse(kg)
    L =["# AIRISP-KG: statistics", "", provenance_line(),
         f"Merged graph: `build/airisp-core-kg.ttl`, {len(g)} triples.", ""]

    onto = Graph().parse(ROOT / cfg["ontology"]["core"])
    classes = sorted(str(c)[len(ak):] for c in onto.subjects(RDF.type, OWL.Class)
                     if isinstance(c, URIRef) and str(c).startswith(ak))
    rows = []
    for c in classes:
        inst = {s for s in g.subjects(RDF.type, AK[c]) if isinstance(s, (URIRef,))}
        blank = sum(1 for s in g.subjects(RDF.type, AK[c]) if not isinstance(s, URIRef))
        a = sum(1 for s in inst if str(s).startswith(ak))
        rows.append([f"`airisp:{c}`", a, len(inst) - a, blank, len(inst) + blank])
    L += ["## Individuals per class (asserted `rdf:type`)", "",
          "Authored = in `airisp:` (ontology file); pipeline = minted from `base_iri` (imported); "
          "blank = blank nodes (e.g. architectural contexts written inline).", ""]
    L += table(["Class", "Authored", "Pipeline", "Blank", "Total"], rows) + [""]

    # per catalogue
    risks = read_csv(STG_RISKS / "risks.csv")
    by_cat = Counter(r["catalogue"] for r in risks)
    with_desc = Counter(r["catalogue"] for r in risks if r["description"])
    cats = {c["catalogue"]: c for c in read_csv(STG_RISKS / "catalogues.csv")}
    excl = Counter(r["catalogue"] for r in read_csv(STG_RISKS / "excluded_risks.csv"))
    L += ["## Imported risks per catalogue", ""]
    L += table(["Catalogue", "Risks", "With description", "Excluded", "Licence"],
               [[cats[c]["title"], by_cat[c], with_desc[c], excl.get(c, 0), cats[c]["license_name"]]
                for c in sorted(by_cat)] + [["**Total**", sum(by_cat.values()), sum(with_desc.values()),
                                              sum(excl.values()), ""]]) + [""]

    # crosswalks
    xw = read_csv(STG_CROSSWALKS / "crosswalks.csv")
    summ = json.loads((STAGING / "stage_summary.json").read_text(encoding="utf-8"))
    L += ["## Crosswalks between imported risks", ""]
    L += table(["Predicate", "Links"], [[f"`skos:{p}`", n] for p, n in sorted(Counter(r["predicate"] for r in xw).items())]
               + [["**Total**", len(xw)]]) + [""]
    L += table(["Nexus mapping file", "Rows", "Kept", "Dropped (reason: count)"],
               [[f, s.get("raw", 0), s.get("kept", 0),
                 ", ".join(f"{k}: {v}" for k, v in s.items() if k not in ("raw", "kept")) or "—"]
                for f, s in summ["crosswalks_per_file"].items()]) + [""]

    # mitigations with candidate links
    ctl = read_csv(STG_MITIGATIONS / "mit_controls.csv")
    L += ["## Mitigations", ""]
    L += table(["Type rule result (MIT top category)", "Controls"],
               [[f"`airisp:{k}`", v] for k, v in sorted(Counter(c["mitigation_class"] for c in ctl).items())]
               + [["**Total MIT controls**", len(ctl)]]) + [""]
    proposed = read_csv(LLM_OUT / "candidates.csv") if (LLM_OUT / "candidates.csv").exists() else []
    accepted = read_csv(STG_MITIGATIONS / "accepted_mitigation_links.csv") if (STG_MITIGATIONS / "accepted_mitigation_links.csv").exists() else []
    manual = read_csv(STG_MITIGATIONS / "manual_mitigation_links.csv") if (STG_MITIGATIONS / "manual_mitigation_links.csv").exists() else []
    mitigates = list(g.triples((None, AK.mitigates, None)))
    L += ["Mitigation→risk links (`airisp:mitigates`):", "",
          f"- curated and reviewed by the authors: {len(manual)} "
          f"({', '.join(f'{k}: {v}' for k, v in sorted(Counter(r['via'] for r in manual).items())) or 'none'}), "
          f"covering {len({r['risk_id'] for r in manual})} risks and {len({r['mitigation_id'] for r in manual})} controls",
          f"- proposed by the LLM (`profile_kg/llm_mitigation/`): {len(proposed)}" + (" (LLM run not done yet)" if not proposed else
                                                                            f" for {len({r['risk_id'] for r in proposed})} risks"),
          f"- LLM proposals accepted by review: {len(accepted)}",
          f"- `airisp:mitigates` triples in the graph: {len(mitigates)} "
          f"({sum(1 for s, _, _ in mitigates if str(s).startswith(ak))} authored in the ontology file, "
          f"{sum(1 for s, _, _ in mitigates if str(s).startswith(base))} on imported controls)", ""]

    # risk patterns
    patterns = sorted(set(g.subjects(RDF.type, AK.RiskPattern)), key=str)
    det = REPORTS / "pattern_detections.csv"
    L += ["## Risk patterns", "", f"- `airisp:RiskPattern` individuals: {len(patterns)}",
          f"- risks indicated by a pattern: {len(set(g.objects(None, AK.indicatesRisk)))}",
          f"- detections in the last validation run: {len(read_csv(det)) if det.exists() else 'not run yet'} "
          "(`build/reports/pattern_detections.csv`)", ""]

    # validation summary pointer
    val = REPORTS / "validation.md"
    if val.exists():
        status = next((l for l in val.read_text(encoding="utf-8").splitlines() if l.startswith("**PASS") or l.startswith("**FAIL")), "")
        L += ["## Validation", "", f"{status} (details: `build/reports/validation.md`).", ""]
    write_text(REPORTS / "stats.md", "\n".join(L))
    for name in ("pattern_rules.csv", "part_effects.csv"):
        if (RULES_OUT / name).exists():
            shutil.copyfile(RULES_OUT / name, REPORTS / name)
    log("  wrote build/reports/stats.md")


if __name__ == "__main__":
    main()
