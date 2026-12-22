from __future__ import annotations

import json
import posixpath
import re
import shutil

from jinja2 import Environment, FileSystemLoader, select_autoescape
from rdflib import RDF, RDFS, BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS, OWL, SKOS, XSD

from scripts.common import BUILD, ROOT, SITE, STG_MITIGATIONS, STG_RISKS, load_config, log, ontology_files, provenance_line, read_csv, write_text
from scripts.merge import bind_prefixes
from scripts.patterns import PATTERNS, SHAPES, Patterns

KG = BUILD / "airisp-core-kg.ttl"
ALIGNMENT = ROOT / "ontology" / "new_design" / "airisp-beam-alignment.ttl"
TEMPLATES = ROOT / "scripts" / "templates"
RENDER_JS = ROOT / "profile_kg" / "shapes_page" / "render.js"
CONTEXTS = [("Task", "Tasks"), ("Domain", "Domains"), ("Capability", "Capabilities"), ("Stakeholder", "Stakeholders"),
            ("AutonomyLevel", "Autonomy levels"), ("LifecycleStage", "Lifecycle stages"),
            ("DeploymentEnvironment", "Deployment environments"), ("RegulatoryContext", "Regulatory contexts")]
TERMS = [(OWL.Class, "Classes"), (OWL.ObjectProperty, "Object properties"), (OWL.DatatypeProperty, "Datatype properties"),
         (OWL.AnnotationProperty, "Annotation properties")]
VOCABULARIES = [("https://w3id.org/dpv/legal/eu/aiact#", "EU AI Act (DPV)"), ("https://w3id.org/dpv/legal/eu#law-", "EU law (DPV)"),
                ("https://w3id.org/dpv/ai#", "DPV-AI"), ("https://w3id.org/dpv/tech#", "DPV-TECH"), ("https://w3id.org/dpv#", "DPV")]
TOP_ROWS = 25


class Site:
    def __init__(self, cfg: dict):
        self.cfg, self.base, self.ak, self.AK = cfg, cfg["base_iri"], cfg["ak_namespace"], Namespace(cfg["ak_namespace"])
        self.g = self._graph()
        self.patterns = Patterns(cfg)
        catalogues = read_csv(STG_RISKS / "catalogues.csv")
        self.attribution = {c["license"]: c["attribution"] for c in catalogues}
        self.attribution.setdefault(cfg["mit_mitigations"]["license"],
                                    "MIT AI Risk Repository mitigation database, via IBM AI Atlas Nexus (CC BY 4.0).")
        self.catalogue_names = {c["catalogue_url"]: c["title"].split(" (")[0] for c in catalogues if c.get("catalogue_url")}
        self.reviewed_links = {(r["mitigation_iri"], r["risk_iri"]) for r in read_csv(STG_MITIGATIONS / "accepted_mitigation_links.csv")}
        self.risks = self.instances(f"{self.base}risk/")
        self.mitigations = self.instances(f"{self.base}mitigation/")
        self.contexts = {s: cls for cls, _ in CONTEXTS for s in self.g.subjects(RDF.type, self.AK[cls])}
        self.entries = {*self.risks, *self.mitigations, *self.contexts}
        self.rows = {**{f"risk/{k}": v for k, v in self.patterns.by_risk().items()},
                     **{f"airisp/{k}": v for k, v in self.patterns.by_context().items()}}

    def _graph(self) -> Graph:
        """The risk and mitigation entries of the KG with the current ontology"""
        g = Graph()
        bind_prefixes(g, self.cfg)
        for path in [*ontology_files(self.cfg), ALIGNMENT]:
            g.parse(path)
        kept = (f"{self.base}risk/", f"{self.base}mitigation/")
        for t in Graph().parse(KG):
            if str(t[0]).startswith(kept):
                g.add(t)
        return g

    def instances(self, prefix: str) -> list[URIRef]:
        return sorted({s for s in self.g.subjects() if str(s).startswith(prefix)}, key=str)

    def rel(self, iri: URIRef) -> str:
        s = str(iri)
        return s[len(self.base):] if s.startswith(self.base) else "airisp/" + s[len(self.ak):]

    def href(self, root: str, o: URIRef) -> str | None:
        if o in self.entries:
            return f"{root}{self.rel(o)}.html"
        if str(o).startswith(self.ak):
            return f"{root}ontology.html#{str(o)[len(self.ak):]}"
        return str(o) if str(o).startswith(("http://", "https://")) and not str(o).startswith(self.base) else None

    def qname(self, o: URIRef) -> str:
        name = self.g.namespace_manager.normalizeUri(o)
        return str(o) if name.startswith("<") else name

    def title(self, s: URIRef) -> str:
        return str(self.g.value(s, self.AK.name) or self.g.value(s, RDFS.label) or self.qname(s))

    def value(self, root: str, o) -> dict:
        if isinstance(o, BNode):
            return {"text": self.expression(o), "href": None}
        if isinstance(o, Literal):
            return {"text": str(o), "href": str(o) if o.datatype == XSD.anyURI and str(o).startswith(("http://", "https://")) else None}
        return {"text": self.title(o) if o in self.entries else self.qname(o), "href": self.href(root, o)}

    def expression(self, o) -> str:
        """Text of a class expression, e.g. a union or a cardinality restriction"""
        if not isinstance(o, BNode):
            return str(o) if isinstance(o, Literal) else self.qname(o).replace("airisp:", "")
        union = self.g.value(o, OWL.unionOf)
        if union is not None:
            return " or ".join(self.expression(x) for x in Collection(self.g, union))
        words = {OWL.cardinality: "exactly", OWL.qualifiedCardinality: "exactly", OWL.minCardinality: "min",
                 OWL.minQualifiedCardinality: "min", OWL.maxCardinality: "max", OWL.maxQualifiedCardinality: "max",
                 OWL.someValuesFrom: "some", OWL.allValuesFrom: "only", OWL.hasValue: "value"}
        prop, target = self.g.value(o, OWL.onProperty), self.g.value(o, OWL.onClass)
        parts = [f"{w} {self.expression(self.g.value(o, p))}" for p, w in words.items() if self.g.value(o, p) is not None]
        return " ".join([self.expression(prop) if prop is not None else "", *parts, self.expression(target) if target is not None else ""]).strip()

    def grouped(self, root: str, pairs) -> list[dict]:
        by_property: dict = {}
        for p, o in pairs:
            by_property.setdefault(self.qname(p), []).append(self.value(root, o))
        return [{"label": p, "values": sorted(v, key=lambda x: (x["text"].lower(), x["href"] or ""))} for p, v in sorted(by_property.items())]

    def catalogue(self, s: URIRef) -> str:
        return ", ".join(sorted({self.catalogue_names[str(o)] for o in self.g.objects(s, DCTERMS.source) if str(o) in self.catalogue_names}))

    def vocabulary_source(self, s: URIRef) -> list[dict]:
        identifier = self.g.value(s, self.AK.identifier)
        out = [{"text": str(identifier), "href": None}] if identifier else []
        for p, mark in ((SKOS.exactMatch, ""), (SKOS.closeMatch, " (closeMatch)"), (SKOS.broadMatch, " (broadMatch)"), (SKOS.relatedMatch, " (relatedMatch)")):
            for o in sorted(self.g.objects(s, p), key=str):
                ns, name = next((v for v in VOCABULARIES if str(o).startswith(v[0])), ("", ""))
                words = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", str(o)[len(ns):])
                out.append({"text": (f"{name}: {words}" if ns else self.qname(o)) + mark, "href": str(o)})
        return out

    def counts(self, s: URIRef) -> dict:
        rows = self.rows.get(self.rel(s), [])
        return {"patterns": len(rows), "specific": sum(r["spec"] for r in rows)}

    def entry(self, s: URIRef) -> dict:
        g, rel = self.g, self.rel(s)
        root = "../" * rel.count("/")
        licence, rows = g.value(s, DCTERMS.license), self.rows.get(rel, [])
        local = posixpath.basename(rel)
        top = sorted(rows, key=lambda r: (not r["spec"], -float(r["lift"]), -r["k"], r["pattern"]["id"], r["r"]))[:TOP_ROWS]
        return {"iri": str(s), "title": self.title(s), "root": root, "ttl": f"{local}.ttl", **self.counts(s),
                "types": [self.value(root, t) for t in sorted(g.objects(s, RDF.type)) if t != OWL.NamedIndividual],
                "description": str(g.value(s, self.AK.description) or ""),
                "props": self.grouped(root, ((p, o) for p, o in g.predicate_objects(s) if p not in (self.AK.description, RDF.type))),
                "incoming": self.grouped(root, ((p, x) for x, p in g.subject_predicates(s) if x in self.entries)),
                "filter": f"risk={local}" if s in self.risks else f"context={local}",
                "kind": "risk" if s in self.risks else "context" if s in self.contexts else "mitigation",
                "top": [{**r, "risk_name": self.patterns.data["risks"][r["r"]]["name"]} for r in top],
                "license": str(licence or ""), "attribution": self.attribution.get(str(licence), ""),
                "reviewed": any((str(s), str(o)) in self.reviewed_links for o in g.objects(s, self.AK.mitigates))}

    def turtle(self, s: URIRef) -> str:
        t = Graph()
        bind_prefixes(t, self.cfg)
        t += self.g.triples((s, None, None))
        t += self.g.triples((None, self.AK.mitigates, s))
        if s in self.risks:
            for r in self.rows.get(self.rel(s), []):
                t.add((URIRef(f"{self.patterns.base}pattern/{r['pattern']['id']}/{r['r']}"), self.AK.indicatesRisk, s))
        return t.serialize(format="turtle")

    def lists(self) -> list[dict]:
        """The overview pages"""
        row = lambda s: {"href": f"{self.rel(s)}.html", "title": self.title(s), "id": posixpath.basename(self.rel(s)), **self.counts(s),
                         "source": self.vocabulary_source(s) if s in self.contexts else []}
        rows = lambda xs: sorted((row(s) for s in xs), key=lambda r: (r["title"].lower(), r["id"]))
        names = sorted({self.catalogue(s) for s in self.risks})
        return [
            {"file": "risks.html", "title": "Risks", "counts": True,
             "intro": "The risks of the three catalogues. Each has its own page and Turtle file, with the risk patterns that indicate it.",
             "sections": [{"title": n, "rows": rows(s for s in self.risks if self.catalogue(s) == n)} for n in names]},
            {"file": "contexts.html", "title": "Context values", "counts": True, "source": True,
             "intro": "The values a risk pattern can require of the system or its workflow, with the source of each value.",
             "sections": [{"title": title, "rows": rows(s for s, c in self.contexts.items() if c == cls)} for cls, title in CONTEXTS]},
            {"file": "mitigations.html", "title": "Mitigations",
             "intro": "Controls that can mitigate the risks of the catalogues.",
             "sections": [{"title": "Mitigations", "rows": rows(self.mitigations)}]}]

    def terms(self) -> list[dict]:
        """Classes and properties of the ontology"""
        g, sections = self.g, []
        individuals = {s for s in g.subjects(RDF.type) if str(s).startswith(self.ak) and s not in self.entries
                       and not any((s, RDF.type, t) in g for t, _ in TERMS)}
        for title, found in [*((title, g.subjects(RDF.type, t)) for t, title in TERMS), ("Individuals", individuals)]:
            rows = []
            for s in sorted({s for s in found if str(s).startswith(self.ak)}, key=lambda x: str(x).lower()):
                hidden = (RDFS.comment, RDFS.label, self.AK.name, self.AK.description)
                rows.append({"id": str(s)[len(self.ak):],
                             "text": " ".join(str(g.value(s, p)) for p in (RDFS.comment, self.AK.description) if g.value(s, p)),
                             "props": self.grouped("", ((p, o) for p, o in g.predicate_objects(s) if p not in hidden and o != OWL.NamedIndividual
                                                        and not (p == RDF.type and o in dict(TERMS))))})
            sections.append({"title": title, "rows": rows})
        return sections

    def downloads(self) -> list[dict]:
        o = self.cfg["ontology"]
        entries = Graph()
        bind_prefixes(entries, self.cfg)
        for s in (*self.risks, *self.mitigations):
            entries += self.g.triples((s, None, None))
        wanted = [("data/risk-patterns.ttl", self.patterns.patterns_ttl, "Risk patterns: structure, required context, risk and statistics"),
                  ("data/risk-pattern-shapes.ttl", self.patterns.shapes_ttl, "One SHACL-SPARQL shape per risk pattern"),
                  ("data/risks-and-mitigations.ttl", entries.serialize(format="turtle"), "Risks and mitigations with their links"),
                  ("ontology/airkg.ttl", (ROOT / o["core"]).read_text(encoding="utf-8"), "AIRISP ontology: classes and properties"),
                  ("ontology/contexts.ttl", (ROOT / o["contexts"]).read_text(encoding="utf-8"), "Context values and their links to DPV"),
                  ("ontology/shapes.ttl", (ROOT / o["shapes"]).read_text(encoding="utf-8"), "SHACL shapes that check the data against the ontology"),
                  ("ontology/airisp-beam-alignment.ttl", ALIGNMENT.read_text(encoding="utf-8"), "Alignment of AIRISP to the BEAM ontology")]
        for path, text, _ in wanted:
            write_text(SITE / path, text)
        return [{"href": path, "what": what, "size": f"{(SITE / path).stat().st_size / 1024:,.0f} kB"} for path, _, what in wanted]

    def write_patterns(self) -> int:
        data = {**self.patterns.data, "contexts": {str(s)[len(self.ak):]: [cls, self.title(s)] for s, cls in sorted(self.contexts.items())}}
        write_text(SITE / "data" / "patterns.js", "window.AIRISP = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
        n = 0
        for ident, text in self.patterns.documents():
            write_text(SITE / "data" / "pattern" / f"{ident}.ttl", text)
            n += 1
        for pid, text in self.patterns.templates():
            write_text(SITE / "data" / "pattern" / f"{pid}.ttl", text)
        return n


def main() -> None:
    missing = [p.name for p in (KG, PATTERNS, SHAPES) if not p.exists()]
    if missing:
        raise SystemExit(f"site: missing in build/: {', '.join(missing)}")
    site = Site(load_config())
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html", "j2"]), keep_trailing_newline=True)
    for child in SITE.iterdir() if SITE.exists() else []:
        if child.name != ".gitkeep":
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    common = {"provenance": provenance_line().replace("`", ""), "base": site.base, "ak": site.ak, "root": ""}
    page = lambda template, name, **values: write_text(SITE / name, env.get_template(template).render(**common, **values))
    for name in ("style.css", "explorer.js"):
        write_text(SITE / name, (TEMPLATES / name).read_text(encoding="utf-8"))
    write_text(SITE / "render.js", RENDER_JS.read_text(encoding="utf-8"))
    for s in sorted(site.entries, key=str):
        e, rel = site.entry(s), site.rel(s)
        write_text(SITE / f"{rel}.html", env.get_template("entry.html.j2").render(**{**common, "root": e["root"]}, e=e))
        write_text(SITE / f"{rel}.ttl", site.turtle(s))
    for x in site.lists():
        page("list.html.j2", x["file"], x=x, active=x["file"])
    page("ontology.html.j2", "ontology.html", sections=site.terms(), active="ontology.html")
    page("data.html.j2", "data.html", files=site.downloads(), active="data.html")
    n = site.write_patterns()
    page("index.html.j2", "index.html", active="index.html")
    log(f"  site: {n} risk patterns, {len(site.risks)} risks, {len(site.mitigations)} mitigations, {len(site.contexts)} context values")


if __name__ == "__main__":
    main()
