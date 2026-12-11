from __future__ import annotations
import json
import os
import posixpath
import re
import shutil

from jinja2 import Environment, FileSystemLoader, select_autoescape
from rdflib import RDF, RDFS, XSD, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, PROV, SKOS

from scripts.common import STG_RISKS, STG_MITIGATIONS, STG_INCIDENTS, BUILD, REPORTS, ROOT, SITE, STAGING, load_config, log, provenance_line, read_csv, write_text
from scripts.merge import bind_prefixes
from scripts.analysis import write_home

# pages for motif evidence systems
SECTIONS = [("risks", "Risks", ["Risk"]),
            ("risk-motifs", "Risk motifs", ["RiskMotif"]),
            ("ai-systems", "Incidents (extracted AI systems)", ["AISystem"]),
            ("mitigations", "Mitigations", ["Mitigation", "TechnicalMitigation", "OrganisationalMitigation"]),
            ("contexts", "Context values", ["Domain", "RegulatoryContext", "DeploymentEnvironment", "Task",
                                            "AutonomyLevel", "LifecycleStage"]),
            ("stakeholders", "Stakeholders", ["Stakeholder"])]
SOURCE_SECTIONS = {"contexts", "stakeholders"}  # shown with Source column


class Site:
    def __init__(self, cfg: dict, g: Graph):
        self.cfg, self.g = cfg, g
        self.base, self.ak = cfg["base_iri"], cfg["ak_namespace"]
        self.AK = Namespace(self.ak)
        bind_prefixes(g, cfg)
        self.entries: dict[URIRef, str] = {}          # IRI -> section id
        for sid, _, classes in SECTIONS:
            for c in classes:
                for s in g.subjects(RDF.type, self.AK[c]):
                    if isinstance(s, URIRef):
                        self.entries.setdefault(s, sid)
        cats = read_csv(STG_RISKS / "catalogues.csv")
        self.attribution = {c["license"]: c["attribution"] for c in cats}
        # catalogue URL to short name
        self.catalogue_names = {c["catalogue_url"]: c["title"].split(" (")[0] for c in cats if c.get("catalogue_url")}
        self.attribution.setdefault(cfg["mit_mitigations"]["license"],
                                    "MIT AI Risk Repository mitigation database, via IBM AI Atlas Nexus (CC BY 4.0).")
        # incidents behind accepted motifs
        inc = STG_INCIDENTS / "incidents.csv"
        self.incidents = {r["url"]: r for r in read_csv(inc) if r.get("url")} if inc.exists() else {}
        self.candidates ={(r["mitigation_iri"], r["risk_iri"]) for r in read_csv(STG_MITIGATIONS / "accepted_mitigation_links.csv")} \
            if (STG_MITIGATIONS / "accepted_mitigation_links.csv").exists() else set()
        # SHACL motif detections from validate
        self.detections: dict[str, dict[URIRef, set]] = {}
        det = REPORTS / "motif_detections.csv"
        for r in read_csv(det) if det.exists() else []:
            at = self.detections.setdefault(r["workflow"], {}).setdefault(URIRef(r["motif"]), set())
            if r.get("location"):
                at.add(URIRef(r["location"]))
        if not det.exists():
            log("  site: build/reports/motif_detections.csv missing - run validate first; system pages show no detections")

    # paths
    def rel(self, iri: URIRef) -> str:
        s = str(iri)
        if s.startswith(self.base):
            return s[len(self.base):]
        return "ak/" + s[len(self.ak):]

    def href(self, from_rel: str, target: URIRef) -> str:
        return posixpath.relpath(self.rel(target) + ".html", posixpath.dirname(from_rel) or ".")

    def qname(self, u: URIRef) -> str:
        try:
            return self.g.namespace_manager.normalizeUri(u)
        except Exception:  # noqa: BLE001
            return str(u)

    def title(self, s: URIRef) -> str:
        v = self.g.value(s, self.AK.name) or self.g.value(s, RDFS.label)
        return str(v) if v else self.qname(s)

    def value(self, from_rel: str, o) -> dict:
        if isinstance(o, Literal):
            if o.datatype == XSD.anyURI and str(o).startswith(("http://", "https://")):   # e.g. incident URLs
                return {"text": str(o), "href": str(o)}
            return {"text": str(o), "href": None}
        if isinstance(o, URIRef):
            if o in self.entries:
                return {"text": self.title(o), "href": self.href(from_rel, o)}
            if str(o).startswith(self.base):  # label for nodes without page
                lab = self.g.value(o, RDFS.label) or self.g.value(o, self.AK.name)
                return {"text": self.element_text(o) if self.is_element(o) else str(lab or self.qname(o)), "href": None}
            if str(o).startswith(("http://", "https://")) and not str(o).startswith(self.ak):
                return {"text": self.qname(o) if self.qname(o) != str(o) else str(o), "href": str(o)}
            return {"text": self.qname(o), "href": None}
        return {"text": "[blank node]", "href": None}

    # motif template structure
    def is_element(self, e: URIRef) -> bool:
        return any(isinstance(x, URIRef) for x in self.g.subjects(self.AK.hasElement, e))

    def element_text(self, e: URIRef) -> str:
        cls = ", ".join(sorted(self.qname(t).replace("ak:", "") for t in self.g.objects(e, RDF.type)
                               if t != OWL.NamedIndividual))
        lab = self.g.value(e, RDFS.label)
        return f"{lab} ({cls})" if lab else cls

    def is_system(self, s: URIRef) -> bool:
        return (s, RDF.type, self.AK.AISystem) in self.g

    def detected(self, s: URIRef) -> dict[URIRef, set]:
        """Motifs detected on system workflows"""
        out: dict[URIRef, set] = {}
        for w in self.g.objects(s, self.AK.hasWorkflow):
            for m, at in self.detections.get(str(w), {}).items():
                out.setdefault(m, set()).update(at)
        return out

    def structure(self, s: URIRef, from_rel: str) -> dict | None:
        """Template or workflow structure"""
        g, AK = self.g, self.AK
        system = self.is_system(s)
        if system:
            wfs = list(g.objects(s, AK.hasWorkflow))
            templates = [a for w in wfs for a in g.objects(w, AK.hasArchitecturalContext)]
            located = set().union(*self.detected(s).values())
            ctx = [o for x in [s, *wfs] for _, o in g.predicate_objects(x) if self.entries.get(o) == "contexts"]
        else:
            templates = [o for o in g.objects(s, AK.requiresContext) if (o, RDF.type, AK.ArchitecturalContext) in g]
            located = set(g.objects(s, AK.manifestsAt))
            ctx = [o for o in g.objects(s, AK.requiresContext) if o not in templates]
        if not templates:
            return None
        els = sorted({e for t in templates for e in g.objects(t, AK.hasElement)}, key=str)
        item = lambda e: {"text": self.element_text(e), "risk": e in located}
        procs = [e for e in els if any(g.objects(e, AK.uses)) or any(g.objects(e, AK.produces))
                 or any(a in els for a in g.subjects(AK.participatedIn, e))]
        agents = lambda p: sorted((a for a in g.subjects(AK.participatedIn, p) if a in els), key=str)
        flows = [{"inputs": [item(x) for x in sorted(g.objects(p, AK.uses), key=str)], "process": item(p),
                  "outputs": [item(x) for x in sorted(g.objects(p, AK.produces), key=str)],
                  "agents": [item(a) for a in agents(p)]} for p in procs]
        linked = (set(procs) | {x for p in procs for r in (AK.uses, AK.produces) for x in g.objects(p, r)}
                  | {a for p in procs for a in agents(p)})
        return {"system": system, "flows": flows, "loose": [item(e) for e in els if e not in linked],
                "mermaid": self.mermaid(els, procs, located),
                "located": [self.element_text(e) for e in els if e in located],
                "contexts": sorted((self.value(from_rel, o) for o in set(ctx)), key=lambda v: v["text"])}

    def system_motifs(self, s: URIRef, from_rel: str) -> list[dict]:
        """Motifs of a system page"""
        g, AK = self.g, self.AK
        found = self.detected(s)
        derived = {m for m in g.subjects(PROV.wasDerivedFrom, s) if m in self.entries}
        rows = []
        for m in derived | {m for m in found if m in self.entries}:
            risk = g.value(m, AK.indicatesRisk)
            rows.append({"motif": self.value(from_rel, m), "identifier": str(g.value(m, AK.identifier) or ""),
                         "risk": self.value(from_rel, risk) if risk is not None else {"text": "–", "href": None},
                         "detected": m in found, "at": sorted(self.element_text(e) for e in found.get(m, ())),
                         "derived": m in derived})
        return sorted(rows, key=lambda r: (r["identifier"], r["motif"]["text"]))

    def detected_in(self, m: URIRef, from_rel: str) -> list[dict]:
        """Other systems matching a motif"""
        derived = set(self.g.objects(m, PROV.wasDerivedFrom))
        out = []
        for w, ms in self.detections.items():
            sys = self.g.value(URIRef(w), self.AK.isWorkflowOf)
            if m in ms and sys in self.entries and sys not in derived:
                out.append(self.value(from_rel, sys))
        return sorted(out, key=lambda v: v["text"])

    def element_class(self, e: URIRef) -> str:
        return ", ".join(sorted(self.qname(t).replace("ak:", "") for t in self.g.objects(e, RDF.type)
                                if t != OWL.NamedIndividual))

    def kind(self, e: URIRef, procs) -> str:
        if e in procs:
            return "process"
        supers = {c for t in self.g.objects(e, RDF.type) for c in self.g.transitive_objects(t, RDFS.subClassOf)}
        return ("model" if self.AK.Model in supers else "data" if self.AK.Data in supers
                else "agent" if self.AK.Agent in supers else "other")

    def mermaid(self, els, procs, located) -> str:
        """Mermaid flowchart of a motif"""
        esc = lambda t: str(t).replace("&", "#amp;").replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")
        ids = {e: f"n{i}" for i, e in enumerate(els)}
        shape = {"data": ('("', '")'), "model": ('[["', '"]]'), "process": ('["', '"]'), "agent": ('{{"', '"}}'), "other": ('["', '"]')}
        lines = ["flowchart LR"]
        for e in els:
            k = self.kind(e, procs)
            lab = esc(self.g.value(e, RDFS.label) or "")
            text = f"<b>{lab}</b><br>{esc(self.element_class(e))}" + ("<br>risk" if e in located else "")
            o, c = shape[k]
            lines.append(f"  {ids[e]}{o}{text}{c}")
        for p in procs:
            # arrow points at the process
            lines += [f"  {ids[x]} -- used by --> {ids[p]}" for x in sorted(self.g.objects(p, self.AK.uses), key=str) if x in ids]
            lines += [f"  {ids[p]} -- produces --> {ids[x]}" for x in sorted(self.g.objects(p, self.AK.produces), key=str) if x in ids]
            lines += [f"  {ids[a]} -- participates in --> {ids[p]}" for a in sorted(self.g.subjects(self.AK.participatedIn, p), key=str) if a in ids]
        lines += ["  classDef data fill:#eef4fb,stroke:#4a78b5,color:#1a1a1a",
                  "  classDef model fill:#ffffff,stroke:#444,stroke-width:2px,color:#1a1a1a",
                  "  classDef process fill:#e6f2e6,stroke:#3d7a3d,color:#1a1a1a",
                  "  classDef agent fill:#fff6e0,stroke:#b5842a,color:#1a1a1a",
                  "  classDef other fill:#f4f4f4,stroke:#888,color:#1a1a1a",
                  "  classDef risk stroke:#c62828,stroke-width:3px"]
        for e in els:
            lines.append(f"  class {ids[e]} {self.kind(e, procs)}")
        lines += [f"  class {ids[e]} risk" for e in els if e in located]
        return "\n".join(lines)

    def examples(self, s: URIRef, from_rel: str) -> list[dict]:
        """Systems a motif derives from"""
        def names(v: str) -> str:
            try:
                xs = json.loads(v) if v.startswith("[") else [v]
            except ValueError:
                xs = [v]
            xs = [x.replace("-", " ") for x in xs if x and x.lower() not in ("none", "unknown")]
            return ", ".join(xs) or "–"
        out = []
        for sys in sorted((x for x in self.g.objects(s, PROV.wasDerivedFrom) if x in self.entries), key=str):
            url = str(self.g.value(sys, self.AK.source) or "")
            r = self.incidents.get(url) or {}
            purpose = "; ".join(x for x in (r.get("gmf_goal", ""), r.get("cset_ai_task", "")) if x)
            out.append({"system": self.value(from_rel, sys), "url": url, "date": r.get("date", ""),
                        "deployer": names(r.get("deployer", "")), "developer": names(r.get("developer", "")),
                        "purpose": purpose or "–", "technology": r.get("gmf_technology") or "–",
                        "data": r.get("cset_data_inputs") or "–", "sector": r.get("cset_sector") or "–"})
        return out

    # origin standard of a value
    VOCAB_SOURCES = [("https://w3id.org/dpv/legal/eu/aiact#", "EU AI Act (DPV)"), ("https://w3id.org/dpv/legal/eu#law-", "EU law (DPV)"),
                     ("https://w3id.org/dpv/ai#", "DPV-AI"), ("https://w3id.org/dpv/tech#", "DPV-TECH"),
                     ("https://w3id.org/dpv#", "DPV")]

    def vocab_source(self, s: URIRef) -> list[dict]:
        out = []
        ident = self.g.value(s, self.AK.identifier)
        if ident:
            oecd = any(str(n).startswith("OECD") for n in self.g.objects(s, SKOS.note))  # domain from OECD list
            out.append({"text": ("OECD, " if oecd else "") + str(ident), "href": None})
        # split camel case names
        words = lambda x: re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", x)
        for p, mark in ((SKOS.exactMatch, ""), (SKOS.closeMatch, " (closeMatch)"),
                        (SKOS.broadMatch, " (broadMatch)"), (SKOS.relatedMatch, " (relatedMatch)")):
            for o in sorted(self.g.objects(s, p), key=str):
                ns, name = next(((n, lab) for n, lab in self.VOCAB_SOURCES if str(o).startswith(n)), ("", ""))
                text = f"{name}: {words(str(o)[len(ns):])}" if ns else self.qname(o)
                out.append({"text": text + mark, "href": str(o)})
        return out

    def catalogue(self, s: URIRef) -> str:
        return ", ".join(sorted({self.catalogue_names[str(o)] for o in self.g.objects(s, DCTERMS.source)
                                 if str(o) in self.catalogue_names}))

    def provenance(self, s: URIRef) -> str:
        """Review provenance of a motif"""
        acc = self.g.value(s, DCTERMS.dateAccepted)
        if acc is None:
            return ""
        names = sorted(str(n) for n in self.g.objects(s, self.AK.reviewedBy))
        adj = self.g.value(s, self.AK.adjudicatedBy)
        join = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
        text = "Reviewed" + (f" by {join(names)}" if names else " by people")
        text += (f", adjudicated by {adj}" if adj is not None else "")
        return text + f"; accepted on {str(acc)[:10]}."

    def why_rows(self, s: URIRef, text: str) -> list[dict]:
        """The LLM reasons of a motif as rows: generalisation, one per element or context, risk location"""
        g, AK = self.g, self.AK
        labels = {str(g.value(e, RDFS.label)) for a in g.objects(s, AK.requiresContext)
                  for e in g.objects(a, AK.hasElement) if g.value(e, RDFS.label)}
        heads = [re.escape(l) + r" \([^()]*\)" for l in sorted(labels, key=len, reverse=True)]
        heads += ["Generalisation", "Risk location", r"Requires \w+ [^:.]{1,60}"]
        parts = re.split(r"(?:^|(?<=[.!?] ))(" + "|".join(heads) + r"): ", text)
        pairs = list(zip(parts[1::2], parts[2::2])) or [("", text)]
        rows = []
        for head, body in pairs:
            kind = ("Generalisation" if head == "Generalisation" else "Risk location" if head == "Risk location"
                    else "Required context" if head.startswith("Requires ") else "Element" if head else "")
            name = head[len("Requires "):] if kind == "Required context" else head if kind == "Element" else ""
            points = [p[:1].upper() + p[1:] for p in re.split(r"(?<=[.!?])\s+(?=[A-Z])|;\s+", body.strip()) if p]
            rows.append({"kind": kind, "name": name, "points": [p.rstrip(".") for p in points]})
        return rows

    def deprecation(self, s: URIRef, from_rel: str) -> dict | None:
        """Deprecation note of a motif"""
        if str(self.g.value(s, OWL.deprecated) or "").lower() != "true":
            return None
        when = self.g.value(s, PROV.invalidatedAtTime)
        rep = self.g.value(s, DCTERMS.isReplacedBy)
        return {"date": str(when)[:10] if when else "", "replaced_by": self.value(from_rel, rep) if rep is not None else None}

    def grouped(self, from_rel: str, pairs) -> list[dict]:
        by_p: dict = {}
        for p, o in pairs:
            by_p.setdefault(p, []).append(o)
        out = []
        for p in sorted(by_p, key=lambda x: self.qname(x)):
            vals = sorted((self.value(from_rel, o) for o in by_p[p]), key=lambda v: (v["text"], v["href"] or ""))
            out.append({"label": self.qname(p), "values": vals})
        return out

    #  build
    def entry(self, s: URIRef) -> dict:
        g, rel = self.g, self.rel(s)
        structure = self.structure(s, rel)
        template_nodes = {o for o in g.objects(s, self.AK.requiresContext) if (o, RDF.type, self.AK.ArchitecturalContext) in g}
        is_motif = (s, RDF.type, self.AK.RiskMotif) in g
        system = self.is_system(s)
        why = str(g.value(s, RDFS.comment) or "") if is_motif else ""
        props = [(p, o) for p, o in g.predicate_objects(s)
                 if p != self.AK.description and not (p == RDF.type and o == OWL.NamedIndividual)
                 and not (is_motif and p == RDFS.comment)                                    # shown under "Why"
                 and not (p == self.AK.requiresContext and o in template_nodes)      # shown under Structure
                 and not (system and (p in (self.AK.hasWorkflow, RDFS.comment)  # shown as workflow note
                                      or self.entries.get(o) == "contexts"))]         # shown under Context
        incoming = [(p, x) for x, p in g.subject_predicates(s) if x in self.entries
                    and not (system and p == PROV.wasDerivedFrom)]                   # shown under Risk motifs
        lic = g.value(s, DCTERMS.license)
        types = sorted(self.qname(t) for t in g.objects(s, RDF.type) if t != OWL.NamedIndividual)
        cand = any((str(s), str(o)) in self.candidates for o in g.objects(s, self.AK.mitigates))
        return {"iri": str(s), "title": self.title(s), "types": types,
                "structure": structure, "provenance": self.provenance(s),
                "deprecated": self.deprecation(s, rel), "why": self.why_rows(s, why) if why else [],
                "examples": self.examples(s, rel) if is_motif else [],
                "detected_in": self.detected_in(s, rel) if is_motif else [],
                "system_motifs": self.system_motifs(s, rel) if system else [],
                "system_note": str(g.value(s, RDFS.comment) or "") if system else "",
                "description": str(g.value(s, self.AK.description) or ""),
                "props": self.grouped(rel, props), "incoming": self.grouped(rel, incoming),
                "license": str(lic) if lic else "", "attribution": self.attribution.get(str(lic), "") if lic else "",
                "ttl_name": posixpath.basename(rel) + ".ttl",
                "candidate_note": "Some ak:mitigates links of this entry were proposed by an LLM and accepted by a human reviewer "
                                  "(staging/mitigations/accepted_mitigation_links.csv)." if cand else ""}

    def turtle(self, s: URIRef) -> str:
        t = Graph()
        bind_prefixes(t, self.cfg)
        for p, o in self.g.predicate_objects(s):
            t.add((s, p, o))
        return t.serialize(format="turtle")


def main() -> None:
    cfg = load_config()
    kg = BUILD / "airkg-core-kg.ttl"
    if not kg.exists():
        log("site: build/airkg-core-kg.ttl missing - run merge first; skipped")
        return
    g = Graph().parse(kg)
    site = Site(cfg, g)
    env = Environment(loader=FileSystemLoader(ROOT / "scripts" / "templates"),
                      autoescape=select_autoescape(["html", "j2"]), keep_trailing_newline=True)
    entry_t, index_t = env.get_template("entry.html.j2"), env.get_template("browse.html.j2")
    # 
    for child in SITE.iterdir() if SITE.exists() else []:
        if child.name == ".gitkeep":
            continue
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    prov = provenance_line()
    rows_by_section: dict[str, list] = {sid: [] for sid, _, _ in SECTIONS}
    for s in sorted(site.entries, key=str):
        rel = site.rel(s)
        root = "../" * rel.count("/")
        e = site.entry(s)
        write_text(SITE / f"{rel}.html", entry_t.render(e=e, root=root, provenance=prov))
        write_text(SITE / f"{rel}.ttl", site.turtle(s))
        ident = g.value(s, site.AK.identifier) or (posixpath.basename(rel) if site.is_system(s) else None)  # incident id
        rows_by_section[site.entries[s]].append(
            {"href": rel + ".html", "title": e["title"] + (" (deprecated)" if e["deprecated"] else ""),
             "type": ", ".join(t.replace("ak:", "") for t in e["types"]),
             "identifier": str(ident) if ident else "", "catalogue": site.catalogue(s),
             "source": site.vocab_source(s) if site.entries[s] in SOURCE_SECTIONS else []})
    sections = [{"id": sid, "title": title, "rows": sorted(rows_by_section[sid], key=lambda r: (r["title"].lower(), r["href"])),
                 "catalogue": any(r["catalogue"] for r in rows_by_section[sid]), "source": sid in SOURCE_SECTIONS}
                for sid, title, _ in SECTIONS]
    write_text(SITE / "browse.html", index_t.render(sections=sections, total=len(site.entries), triples=len(g),
                                                     base=cfg["base_iri"], root="", provenance=prov))
    log(f"  site: {len(site.entries)} entries -> {len(site.entries) * 2 + 1} files in site/")
    write_home(site, env, prov)   # index.html: analysis, example, data


if __name__ == "__main__":
    main()
