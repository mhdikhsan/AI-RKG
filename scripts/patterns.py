from __future__ import annotations

import re
from collections import defaultdict

from rdflib import RDFS, Graph, Namespace, URIRef
from rdflib.namespace import DCTERMS, PROV

from scripts.common import BUILD, read_csv

PATTERNS = BUILD / "risk-patterns.ttl"
SHAPES = BUILD / "risk-pattern-shapes.ttl"
INCIDENT_LINKS = BUILD / "incident_links.csv"
SOURCE_RISK_BASE = "http://example.org/airkg/risk/"
INCIDENT_PROFILES = 2501
KINDS = {"AR": "architecture", "AP": "application", "CO": "combination"}
FLOWS = ("participatedIn", "produces", "uses")
CATALOGUES = {"https://www.ibm.com/docs/en/watsonx/saas?topic=ai-risk-atlas": "ibm", "https://airisk.mit.edu/": "mit",
              "https://owasp.org/www-project-top-10-for-large-language-model-applications/": "owasp"}


def patterns_by_risk() -> dict[str, set[str]]:
    """Identifiers of the risk patterns per risk id"""
    out = defaultdict(set)
    for pid, risk in re.findall(r'^    airisp:identifier "([^"/]+)/([^"]+)" ;', PATTERNS.read_text(encoding="utf-8"), re.M):
        out[risk].add(pid)
    return out


class Patterns:
    """The risk patterns and their shapes, read from the two Turtle files in build/"""

    def __init__(self, cfg: dict):
        self.ak, self.base = cfg["ak_namespace"], cfg["base_iri"] + "data/"
        self.patterns_ttl = PATTERNS.read_text(encoding="utf-8").replace(SOURCE_RISK_BASE, cfg["base_iri"] + "risk/")
        self.shapes_ttl = SHAPES.read_text(encoding="utf-8")
        self.data = self._table()

    def _table(self) -> dict:
        g, ak, base = Graph().parse(data=self.patterns_ttl, format="turtle"), Namespace(self.ak), self.base
        order = re.findall(r'^    airisp:identifier "([^"]+)" ;', self.patterns_ttl, re.M)
        severity = dict(re.findall(rf"dct:source <{re.escape(base)}pattern/([^>]+)> ;\n.*\n    sh:severity sh:(\w+)", self.shapes_ttl))
        lift1 = {f"{pid}/{risk}": lift for risk, pid, lift in re.findall(
            r"\((\S+)\): the system contains risk pattern (\S+) \(.*?; lift ([\d.]+)\)", self.shapes_ttl)}
        level = {prop: "system" if var == "$this" else "workflow"
                 for var, prop in re.findall(r"(\$this|\?wf) airisp:(has\w+)/skos", self.shapes_ttl)}
        position = lambda e: int(str(e).rsplit("/p", 1)[1]) - 1
        patterns, groups, risks, index = [], [], {}, {}
        for ident in order:
            pid, risk = ident.split("/", 1)
            s = URIRef(f"{base}pattern/{ident}")
            if pid not in index:
                index[pid] = len(patterns)
                elements = sorted(g.objects(URIRef(f"{base}pattern/{pid}/ac"), ak.hasElement), key=position)
                description, kind = str(g.value(s, ak.description)), KINDS[pid[:2]]
                required = "" if kind == "architecture" else description.split("  ||  ")[-1]
                context = [item.split("=", 1) for item in required.split("; ") if item]
                patterns.append({
                    "id": pid, "kind": kind, "s": int(g.value(s, ak.support)), "x": int(g.value(s, ak.explicitSupport)),
                    "L": [str(g.value(e, RDFS.label)).split(" ", 1)[1] for e in elements],
                    "E": sorted([position(e), flow, position(o)] for e in elements for flow in FLOWS for o in g.objects(e, ak[flow])),
                    "C": [[cls, "has" + cls, level["has" + cls], value] for cls, value in context], "d": description})
            found = sorted(re.search(r"/case/([^/]+)/", str(o))[1] for o in g.objects(s, PROV.wasDerivedFrom))
            located, iri = g.value(s, ak.manifestsAt), g.value(s, ak.indicatesRisk)
            groups.append({"p": index[pid], "r": risk, "k": len(found), "share": str(g.value(s, ak.share)),
                           "lift": str(g.value(s, ak.lift)), "lift1": lift1[ident], "spec": severity[ident] == "Warning",
                           "fn": position(located) if located else None, "f": found})
            if risk not in risks:
                catalogue = str(g.value(iri, DCTERMS.source))
                risks[risk] = {"iri": str(iri), "name": str(g.value(iri, RDFS.label)), "cat": CATALOGUES[catalogue],
                               "cat_url": catalogue}
        for x in sorted(groups, key=lambda x: float(x["lift"])):
            risks[x["r"]]["n"] = round(x["k"] / patterns[x["p"]]["s"] / float(x["lift"]) * INCIDENT_PROFILES)
        incidents = {i for x in groups for i in x["f"]}
        urls = {i: f"https://incidentdatabase.ai/cite/{i[5:]}/" for i in incidents if i.startswith("aiid-")}
        urls |= {r["incident_id"]: r["url"] for r in read_csv(INCIDENT_LINKS) if r["incident_id"] in incidents}
        return {"base": base, "specific": {"min_lift": 3, "min_reporting": 3}, "incidents": INCIDENT_PROFILES,
                "patterns": patterns, "groups": groups, "risks": dict(sorted(risks.items())), "urls": dict(sorted(urls.items()))}

    def _blocks(self):
        head, *blocks = self.patterns_ttl.split("\n\n<")
        start = re.compile(re.escape(self.base) + r"pattern/([^/>]+)/([^>]+)> a airisp:RiskPattern ;")
        statements, templates, risks = {}, {}, {}
        for block in blocks:
            m = start.match(block)
            if not m:
                risks[block.split(">", 1)[0].rsplit("/", 1)[1]] = "<" + block.strip()
                continue
            node = f"<{self.base}pattern/{m[1]}/ac>"
            statement, *template = ("<" + block.strip()).split("\n" + node, 1)
            statements[f"{m[1]}/{m[2]}"] = statement
            if template:
                templates[m[1]] = node + template[0]
        return head, statements, templates, risks

    def documents(self):
        """(pattern id/risk id, Turtle) per risk pattern: the RiskPattern, its template, its risk and its shape"""
        head, statements, templates, risks = self._blocks()
        shape_head, *shapes = self.shapes_ttl.split("\n\nrps:")
        prefixes = sorted({line for line in (head + "\n" + shape_head).splitlines() if line.startswith("@prefix")})
        declare = next(b for b in shapes if b.startswith("prefixes "))
        shape_of = {re.search(r"/pattern/([^>]+)> ;", b)[1]: "rps:" + b.strip() for b in shapes if b is not declare}
        for ident, statement in statements.items():
            pid, risk = ident.split("/", 1)
            parts = ["\n".join(prefixes), statement, templates.get(pid), risks[risk], "rps:" + declare.strip(), shape_of[ident]]
            yield ident, "\n\n".join(p for p in parts if p) + "\n"

    def templates(self):
        """(pattern id, Turtle) per architectural template, shared by the risks of one pattern"""
        head, _, templates, _ = self._blocks()
        prefixes = "\n".join(line for line in head.splitlines() if line.startswith(("@prefix airisp:", "@prefix rdfs:")))
        for pid, text in templates.items():
            yield pid, f"{prefixes}\n\n{text}\n"

    def _rows(self, keys) -> dict[str, list[dict]]:
        out = defaultdict(list)
        for x in self.data["groups"]:
            p = self.data["patterns"][x["p"]]
            for key in keys(x, p):
                out[key].append({**x, "pattern": p})
        return out

    def by_risk(self) -> dict[str, list[dict]]:
        return self._rows(lambda x, p: [x["r"]])

    def by_context(self) -> dict[str, list[dict]]:
        return self._rows(lambda x, p: [c[3] for c in p["C"]])
