from __future__ import annotations

import shutil
from collections import Counter, defaultdict
from itertools import combinations

from rdflib import RDF, RDFS, Graph, Namespace, URIRef
from rdflib.namespace import DCTERMS, PROV, SKOS

from scripts.common import BUILD, QUERIES, REPORTS, ROOT, SITE, log, read_csv, write_text

VOID = Namespace("http://rdfs.org/ns/void#")
DEFAULT_DOMAIN = "transportation_and_storage"    # worked example shown first (falls back to the largest domain)
CONTEXT_LABEL = {"Task": "Task", "AutonomyLevel": "Autonomy level", "Domain": "Domain",
                 "DeploymentEnvironment": "Deployment environment", "LifecycleStage": "Lifecycle stage",
                 "RegulatoryContext": "Regulatory context"}
PROPERTY_LABEL = {"hasTask": "Task", "hasDomain": "Domain", "hasLifecycleStage": "Lifecycle stage",
                  "hasDeploymentEnvironment": "Deployment environment", "hasAutonomyLevel": "Autonomy level",
                  "hasRegulatoryContext": "Regulatory context"}
INVERSE = {"broadMatch": "narrowMatch", "narrowMatch": "broadMatch"}   # seen from the motif's risk
HEAT_STEPS = 5    # validated blue ramp; step 0 = none


def local(iri) -> str:
    return str(iri).rsplit("#", 1)[-1].rsplit("/", 1)[-1]


def and_join(items: list[str]) -> str:
    return " and ".join(items) if len(items) < 3 else ", ".join(items[:-1]) + " and " + items[-1]


def sentence(s: str) -> str:
    return s[:1].upper() + s[1:]


def short_label(s: str, n: int = 26) -> str:
    """Column label: first part of the name, cut to n characters"""
    s = s.split(";")[0].strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def shown(name: str) -> str:
    """Query text for the page, without comment lines"""
    lines = (QUERIES / name).read_text(encoding="utf-8").splitlines()
    return "\n".join(l for l in lines if not l.startswith("#")).strip()


def bars(rows: list[dict]) -> dict:
    scale = max((r["n"] for r in rows), default=1) or 1
    for r in rows:
        r["pct"] = 100 * r["n"] / scale
    return {"rows": rows, "scale": scale}


class Analysis:
    def __init__(self, site):
        self.site, self.g = site, site.g
        self.AK = site.AK
        self.page = "index"                       # rel path of the page, for links
        self.systems = {str(s) for s in self.g.subjects(RDF.type, self.AK.AISystem)}

    def query(self, name: str) -> list[dict]:
        text = (QUERIES / name).read_text(encoding="utf-8")
        return [dict(r.asdict()) for r in self.g.query(text)]

    def link(self, iri) -> dict:
        return self.site.value(self.page, URIRef(iri))

    # risk motifs (cq01, cq04) and SHACL detections
    def motifs(self) -> list[dict]:
        ctx, words = defaultdict(list), defaultdict(list)
        for r in self.query("cq04_required_context.rq"):
            if r.get("context") is not None:
                cls = CONTEXT_LABEL.get(local(r["contextClass"]), local(r["contextClass"]))
                ctx[str(r["motif"])].append(f"{cls}: {r['contextName']}")
                words[str(r["motif"])].append(f"{cls.lower()} is {r['contextName']}")
        out = []
        for r in self.query("cq01_motif_risks.rq"):
            m = str(r["motif"])
            out.append({"iri": m, "id": str(r["identifier"]), "motif": self.link(m), "risk": self.link(r["risk"]),
                        "risk_iri": str(r["risk"]), "catalogue": self.site.catalogue(URIRef(r["risk"])) or "",
                        "contexts": sorted(ctx.get(m, [])), "context_words": and_join(sorted(words.get(m, []))),
                        "sources": int(r["sources"])})
        return out

    def detections(self, motif_iris: set[str]) -> tuple[dict[str, set], int]:
        """Systems per motif; detections of motifs outside the KG (authored SHACL test motifs) are counted and dropped"""
        by_motif: dict[str, set] = defaultdict(set)
        self.located: dict[tuple, set] = defaultdict(set)       # (system, motif) -> element labels
        dropped = 0
        for r in read_csv(REPORTS / "motif_detections.csv"):
            if r["motif"] not in motif_iris:
                dropped += 1
                continue
            s = self.g.value(URIRef(r["workflow"]), self.AK.isWorkflowOf)
            if s is not None:
                by_motif[r["motif"]].add(str(s))
                lab = self.g.value(URIRef(r["location"]), RDFS.label) if r.get("location") else None
                if lab is not None:
                    self.located[(str(s), r["motif"])].add(str(lab))
        return by_motif, dropped

    def reach(self, motifs: list[dict], detected: dict[str, set]) -> dict:
        rows = []
        for m in motifs:
            src = {str(s) for s in self.g.objects(URIRef(m["iri"]), PROV.wasDerivedFrom)}
            d = detected.get(m["iri"], set())
            other = len(d - src)
            rows.append({**m, "derived": len(src), "other": other, "total": len(src) + other,
                         "level": "application" if m["contexts"] else "architectural",
                         "segments": [("s1", len(src), "incidents it was derived from"),
                                      ("s2", other, "other incidents where it is detected")]})
        rows.sort(key=lambda r: (r["level"] != "architectural", r["id"]))
        scale = max((r["total"] for r in rows), default=1) or 1
        for r in rows:
            r["segments"] = [{"cls": c, "n": n, "label": lab, "pct": 100 * n / scale} for c, n, lab in r["segments"] if n]
        arch = [r for r in rows if r["level"] == "architectural"]
        widest = max(arch, key=lambda r: r["total"], default=None)
        return {"rows": rows, "scale": scale, "widest": widest,
                "widest_pct": round(100 * widest["total"] / len(self.systems)) if widest and self.systems else 0}

    # catalogue coverage (cq02)
    def coverage(self) -> dict:
        risks: dict[str, dict] = {}
        for r in self.query("cq02_risk_coverage.rq"):
            x = risks.setdefault(str(r["risk"]), {"risk": self.link(r["risk"]), "motifs": set(), "via": set()})
            if r.get("motif") is not None:
                x["motifs"].add(local(r["motif"]))
                x["via"].add(str(r["via"]))
        by_cat: dict[str, dict] = {}
        for iri, x in risks.items():
            cat = self.site.catalogue(URIRef(iri)) or "Other"
            c = by_cat.setdefault(cat, {"name": cat, "total": 0, "covered": []})
            c["total"] += 1
            if x["motifs"]:
                c["covered"].append({"risk": x["risk"], "motifs": sorted(x["motifs"]),
                                     "via": next(v for v in ("direct", "exact or close match", "narrower risk")
                                                 if v in x["via"])})
        cats = sorted(by_cat.values(), key=lambda c: -c["total"])
        for c in cats:
            c["n"] = len(c["covered"])
            c["pct"] = 100 * c["n"] / c["total"] if c["total"] else 0
            c["covered"].sort(key=lambda v: v["risk"]["text"].lower())
        total, n = sum(c["total"] for c in cats), sum(c["n"] for c in cats)
        return {"catalogues": cats, "total": total, "n": n, "pct": round(100 * n / total) if total else 0}

    # required contexts (cq04) and context changes (cq05)
    def contexts(self) -> dict:
        by_class: dict[str, list] = defaultdict(list)
        for r in self.query("cq04_required_context.rq"):
            if r.get("context") is not None:
                by_class[CONTEXT_LABEL.get(local(r["contextClass"]), local(r["contextClass"]))].append(
                    f"{r['identifier']} ({r['contextName']})")
        rows = [{"label": k, "n": len(v), "tip": "; ".join(sorted(v))} for k, v in by_class.items()]
        rows.sort(key=lambda r: (-r["n"], r["label"]))
        return bars(rows)

    def context_changes(self, motifs: list[dict]) -> dict:
        classes: dict[str, frozenset] = defaultdict(frozenset)
        for r in self.query("cq05_motif_architecture.rq"):
            classes[str(r["motif"])] |= {local(r["class"])}
        # motifs with the same element classes, kept when they indicate different risks
        by_arch: dict[frozenset, list] = defaultdict(list)
        for m in motifs:
            if classes.get(m["iri"]):
                by_arch[classes[m["iri"]]].append(m)
        groups = []
        for cls, ms in by_arch.items():
            if len({m["risk"]["text"] for m in ms}) < 2:
                continue
            ms = sorted(ms, key=lambda m: (bool(m["contexts"]), m["id"]))
            groups.append({"classes": ", ".join(sorted(cls)), "risks": len({m["risk"]["text"] for m in ms}),
                           "rows": [{**m, "applies": "; ".join(m["contexts"]) or "Any context"} for m in ms]})
        groups.sort(key=lambda x: (-len(x["rows"]), x["classes"]))
        return {"groups": groups, "motifs": sum(len(x["rows"]) for x in groups)}

    # detections per task or domain (cq07)
    def heatmap(self, motifs: list[dict], detected: dict[str, set], prop: str) -> dict:
        values: dict[str, set] = defaultdict(set)
        for r in self.query("cq07_system_context.rq"):
            if local(r["property"]) == prop:
                values[str(r["system"])].add(str(r.get("valueName") or local(r["value"])))
        col_count = Counter(v for vs in values.values() for v in vs)
        unset = len(self.systems - set(values))
        cols = sorted(col_count, key=lambda c: (-col_count[c], c)) + (["Not set"] if unset else [])
        rows, peak = [], 1
        for m in sorted(motifs, key=lambda m: m["id"]):
            c = Counter(v for s in detected.get(m["iri"], ()) for v in (values.get(s) or {"Not set"}))
            rows.append({"motif": m, "cells": [c[col] for col in cols], "total": len(detected.get(m["iri"], ()))})
            peak = max([peak, *c.values()])
        for r in rows:
            r["cells"] = [{"n": n, "step": 0 if not n else 1 + min(HEAT_STEPS - 1, (n - 1) * HEAT_STEPS // peak),
                           "tip": f"{r['motif']['id']} in {col}: {n} incident{'s' if n != 1 else ''}"}
                          for n, col in zip(r["cells"], cols)]
        return {"cols": [{"name": c, "short": short_label(c)} for c in cols], "rows": rows, "label": PROPERTY_LABEL[prop]}

    @staticmethod
    def codetection(motifs: list[dict], detected: dict[str, set], top: int = 5) -> list[dict]:
        ids = {m["iri"]: m for m in motifs}
        out = []
        for a, b in combinations(sorted(detected), 2):
            shared = len(detected[a] & detected[b])
            if shared and a in ids and b in ids:
                out.append({"a": ids[a], "b": ids[b], "shared": shared,
                            "pct": round(100 * shared / len(detected[a] | detected[b]))})
        out.sort(key=lambda r: (-r["shared"], -r["pct"], r["a"]["id"], r["b"]["id"]))
        return out[:top]

    # stakeholders per risk (cq06)
    def affects(self) -> dict[str, set]:
        out: dict[str, set] = defaultdict(set)
        for r in self.query("cq06_affected_stakeholders.rq"):
            out[str(r["risk"])].add(str(r["stakeholderName"]))
        return out

    # context completeness (cq07)
    def completeness(self) -> dict:
        have: dict[str, set] = defaultdict(set)
        for r in self.query("cq07_system_context.rq"):
            have[PROPERTY_LABEL[local(r["property"])]].add(str(r["system"]))
        total = len(self.systems)
        rows = [{"label": lab, "n": len(have.get(lab, ())), "total": total,
                 "pct": 100 * len(have.get(lab, ())) / total if total else 0} for lab in PROPERTY_LABEL.values()]
        rows.sort(key=lambda r: -r["n"])
        return {"rows": rows, "total": total}

    # worked example: risks of one domain (cq08, cq09, cq03, cq06)
    def arises_at(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = defaultdict(list)
        for r in self.query("cq03_risk_location.rq"):
            lab = self.g.value(URIRef(r["element"]), RDFS.label)
            out[str(r["motif"])].append(str(lab or local(r["element"])))
        return out

    def chain(self, motif: str) -> list[str]:
        """One sentence per process of the motif: what it uses and what it produces"""
        g, AK = self.g, self.AK
        arch = [o for o in g.objects(URIRef(motif), AK.requiresContext) if (o, RDF.type, AK.ArchitecturalContext) in g]
        els = {e for a in arch for e in g.objects(a, AK.hasElement)}
        lab = lambda e: str(g.value(e, RDFS.label) or local(e))
        out = []
        for p in sorted((e for e in els if any(g.objects(e, AK.uses)) or any(g.objects(e, AK.produces))), key=str):
            ins = and_join(sorted(lab(x) for x in g.objects(p, AK.uses)))
            outs = and_join(sorted(lab(x) for x in g.objects(p, AK.produces)))
            s = lab(p) + (f" uses {ins}" if ins else "") + (" and" if ins and outs else "") + (f" produces {outs}" if outs else "")
            out.append(sentence(s))
        return out

    def crosswalks(self) -> dict[str, dict]:
        out: dict[str, dict] = defaultdict(lambda: {"listed": [], "related": 0})
        seen = set()
        for r in self.query("cq09_risk_crosswalks.rq"):
            kind = local(r["mapping"])
            if r["inverse"].toPython():
                kind = INVERSE.get(kind, kind)
            if (str(r["risk"]), kind, str(r["other"])) in seen:
                continue
            seen.add((str(r["risk"]), kind, str(r["other"])))
            if kind == "relatedMatch":
                out[str(r["risk"])]["related"] += 1
            else:
                cat = self.site.catalogue(URIRef(r["other"]))
                out[str(r["risk"])]["listed"].append({"rel": f"skos:{kind}", "risk": self.link(r["other"]),
                                                      "catalogue": cat})
        return out

    def example(self, motifs: list[dict], detected: dict[str, set]) -> dict:
        info = {m["iri"]: m for m in motifs}
        on_system: dict[str, set] = defaultdict(set)
        for m, ss in detected.items():
            for s in ss:
                on_system[s].add(m)
        domains: dict[str, dict] = {}
        for r in self.query("cq08_domain_risks.rq"):
            d = domains.setdefault(str(r["domain"]), {"key": local(r["domain"]), "name": str(r["domainName"]),
                                                     "systems": set(), "found": defaultdict(set)})
            d["systems"].add(str(r["system"]))
            if r.get("motif") is not None:
                d["found"][str(r["motif"])].add(str(r["system"]))
        arises, walks, affects = self.arises_at(), self.crosswalks(), self.affects()
        query_text = shown("cq08_domain_risks.rq")
        out = []
        for d in domains.values():
            for s in d["systems"]:
                for m in on_system.get(s, ()):
                    d["found"][m].add(s)
            n = len(d["systems"])
            by_risk: dict[str, dict] = {}
            for m, ss in d["found"].items():
                if m not in info:
                    continue
                x = info[m]
                r = by_risk.setdefault(x["risk_iri"], {
                    "risk": x["risk"], "catalogue": x["catalogue"], "systems": set(), "motifs": [],
                    "affects": sorted(affects.get(x["risk_iri"], [])),
                    "listed": walks.get(x["risk_iri"], {}).get("listed", []),
                    "related": walks.get(x["risk_iri"], {}).get("related", 0)})
                r["systems"] |= ss
                r["motifs"].append({**x, "found": len(ss), "chain": self.chain(m),
                                    "arises": and_join(sorted(set(arises.get(m, []))))})
            rows = list(by_risk.values())
            for r in rows:
                r["found"] = len(r["systems"])
                r["pct"], r["share"] = 100 * r["found"] / n, round(100 * r["found"] / n)
                r["motifs"].sort(key=lambda x: (-x["found"], x["id"]))
            rows.sort(key=lambda r: (-r["found"], r["risk"]["text"]))
            incidents = sorted((self.link(s) for s in d["systems"]), key=lambda v: v["text"])
            out.append({"key": d["key"], "name": d["name"], "n": n, "rows": rows, "incidents": incidents,
                        "motifs": sum(len(r["motifs"]) for r in rows)})
        out.sort(key=lambda d: (-d["n"], d["name"]))
        default = next((d["key"] for d in out if d["key"] == DEFAULT_DOMAIN), out[0]["key"] if out else "")
        return {"domains": out, "default": default, "query": query_text}

    def why(self, m: dict) -> dict:
        """A motif as the why and how of a risk: its processes and where the risk sits"""
        if not hasattr(self, "_arises"):
            self._arises = self.arises_at()
        return {**m, "chain": self.chain(m["iri"]), "arises": and_join(sorted(set(self._arises.get(m["iri"], []))))}

    # UC1 integrated risk hub (cq10, cq09, cq06)
    def hub(self, motifs: list[dict], detected: dict[str, set]) -> dict:
        g, AK = self.g, self.AK
        walks, affects = self.crosswalks(), self.affects()
        out = []
        for r in self.query("cq10_risk_hub.rq"):
            iri = str(r["risk"])
            ms = sorted((m for m in motifs if m["risk_iri"] == iri), key=lambda m: m["id"])
            derived = {str(s) for m in ms for s in g.objects(URIRef(m["iri"]), PROV.wasDerivedFrom)}
            found = {s for m in ms for s in detected.get(m["iri"], ())}
            controls = sorted((self.link(c) for c in g.subjects(AK.mitigates, URIRef(iri))), key=lambda v: v["text"])
            out.append({"key": local(iri), "risk": self.link(iri), "catalogue": self.site.catalogue(URIRef(iri)) or "",
                        "motifs": [self.why(m) for m in ms], "derived": int(r["incidents"]),
                        "other": len(found - derived), "mitigations": controls,
                        "incidents": sorted((self.link(s) for s in derived), key=lambda v: v["text"]),
                        "affects": sorted(affects.get(iri, [])),
                        "listed": walks.get(iri, {}).get("listed", []), "related": walks.get(iri, {}).get("related", 0)})
        out.sort(key=lambda x: x["risk"]["text"].lower())
        default = next((x["key"] for x in out if "prompt injection" in x["risk"]["text"].lower()),
                       out[0]["key"] if out else "")
        return {"risks": out, "default": default, "query": shown("cq10_risk_hub.rq")}

    # UC2 risk identification in a system (SHACL detections, cq07)
    def identify(self, motifs: list[dict], detected: dict[str, set]) -> dict:
        g = self.g
        info = {m["iri"]: m for m in motifs}
        derived_of, on_system = defaultdict(set), defaultdict(set)
        for m in motifs:
            for s in g.objects(URIRef(m["iri"]), PROV.wasDerivedFrom):
                derived_of[str(s)].add(m["iri"])
        for m, ss in detected.items():
            for s in ss:
                on_system[s].add(m)
        context = defaultdict(list)
        for r in self.query("cq07_system_context.rq"):
            context[str(r["system"])].append((PROPERTY_LABEL[local(r["property"])],
                                              str(r.get("valueName") or local(r["value"]))))
        affects = self.affects()
        out = []
        for s in self.systems:
            by_risk: dict[str, dict] = {}
            for m in sorted(on_system[s] | derived_of[s], key=lambda i: info[i]["id"] if i in info else i):
                if m not in info:
                    continue
                x = info[m]
                r = by_risk.setdefault(x["risk_iri"], {"risk": x["risk"], "catalogue": x["catalogue"], "motifs": [],
                                                       "affects": sorted(affects.get(x["risk_iri"], []))})
                r["motifs"].append({**self.why(x), "here": and_join(sorted(self.located.get((s, m), ()))),
                                    "derived": m in derived_of[s], "detected": m in on_system[s]})
            rows = sorted(by_risk.values(), key=lambda r: r["risk"]["text"].lower())
            out.append({"key": local(s), "system": self.link(s), "rows": rows,
                        "source": str(g.value(URIRef(s), self.AK.source) or ""),
                        "context": sorted(set(context.get(s, [])))})
        out.sort(key=lambda x: x["system"]["text"].lower())
        default = next((x["key"] for x in out if x["key"].endswith("1137")),
                       max(out, key=lambda x: len(x["rows"]))["key"] if out else "")
        return {"systems": out, "default": default}

    # namespaces and licences per part (dataset.ttl)
    def resource(self) -> dict:
        cfg = self.site.cfg
        parts = []
        if (BUILD / "dataset.ttl").exists():
            d = Graph().parse(BUILD / "dataset.ttl")
            for s in d.subjects(RDF.type, VOID.Dataset):
                parts.append({"title": str(d.value(s, DCTERMS.title) or local(s)).split(" (")[0],
                              "triples": int(d.value(s, VOID.triples) or 0),
                              "license": str(d.value(s, DCTERMS.license) or ""),
                              "license_name": self.license_name(str(d.value(s, DCTERMS.license) or ""))})
            parts.sort(key=lambda p: -p["triples"])
        ns =[{"prefix": "ak", "iri": cfg["ak_namespace"], "what": "Ontology classes, properties and context values"},
              {"prefix": "", "iri": cfg["base_iri"], "what": "Instances: risk/, motif/, system/, mitigation/"},
              {"prefix": "prov", "iri": str(PROV), "what": "Evidence, motif derived from incident systems"},
              {"prefix": "skos", "iri": str(SKOS), "what": "Crosswalks between catalogue risks"},
              {"prefix": "dct", "iri": str(DCTERMS), "what": "Sources, licences, review dates"}]
        return {"parts": parts, "namespaces": ns, "files": self.files()}

    def files(self) -> list[dict]:
        o = self.site.cfg["ontology"]
        wanted = [("ontology", ROOT / o["core"], "Ontology: classes and properties"),
                  ("ontology", ROOT / o["contexts"], "Context values and imported vocabulary terms"),
                  ("ontology", ROOT / o["shapes"], "SHACL shapes: validation and motif detection"),
                  ("data", BUILD / "airkg-core-kg.ttl", "Knowledge graph (Turtle)"),
                  ("data", BUILD / "airkg-core-kg.nt", "Knowledge graph (N-Triples)"),
                  ("data", BUILD / "dataset.ttl", "Dataset description (VoID)")]
        out = []
        for folder, src, what in wanted:
            if not src.exists():
                continue
            (SITE / folder).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, SITE / folder / src.name)
            out.append({"href": f"{folder}/{src.name}", "name": src.name, "what": what,
                        "size": f"{src.stat().st_size / 1024:,.0f} kB"})
        return out

    @staticmethod
    def license_name(url: str) -> str:
        for key, name in (("by-sa/4.0", "CC BY-SA 4.0"), ("by/4.0", "CC BY 4.0"), ("LICENSE-2.0", "Apache 2.0")):
            if key in url:
                return name
        return url or "not stated"

    def build(self) -> dict:
        motifs = self.motifs()
        detected, dropped = self.detections({m["iri"] for m in motifs})
        reach = self.reach(motifs, detected)
        cov = self.coverage()
        hit = len({s for v in detected.values() for s in v})
        g = self.g
        facts = [("Triples", f"{len(g):,}"),
                 ("Risk motifs", str(len(motifs))),
                 ("Catalogue risks", f"{cov['total']} from {len(cov['catalogues'])} catalogues"),
                 ("Incidents", f"{len(self.systems)} from AIID and AVID"),
                 ("Mitigations", f"{len({s for c in ('Mitigation', 'TechnicalMitigation', 'OrganisationalMitigation') for s in g.subjects(RDF.type, self.AK[c])}):,}")]
        return {"facts": facts, "levels": Counter(r["level"] for r in reach["rows"]),
                "reach": reach, "coverage": cov, "contexts": self.contexts(),
                "changes": self.context_changes(motifs), "heat_task": self.heatmap(motifs, detected, "hasTask"),
                "heat_domain": self.heatmap(motifs, detected, "hasDomain"),
                "codetect": self.codetection(motifs, detected),
                "detected_systems": hit, "detected_pct": round(100 * hit / len(self.systems)) if self.systems else 0,
                "completeness": self.completeness(), "dropped": dropped,
                "example": self.example(motifs, detected), "hub": self.hub(motifs, detected),
                "identify": self.identify(motifs, detected), "resource": self.resource()}


def write_home(site, env, provenance: str) -> None:
    data = Analysis(site).build()
    write_text(SITE / "index.html", env.get_template("home.html.j2").render(
        a=data, root="", provenance=provenance, base=site.cfg["base_iri"], ak=site.cfg["ak_namespace"]))
    log(f"  site: index.html ({len(data['reach']['rows'])} motifs, {len(data['example']['domains'])} domains in the example; "
        f"{data['dropped']} detection rows of motifs outside the KG left out)")
