from __future__ import annotations

import copy
import json
import re
import unicodedata
from pathlib import Path

from rdflib import OWL, RDF, RDFS, URIRef
from rdflib.collection import Collection

from llm_mitigation.config import Config, load_config
from llm_mitigation.ontology import Ontology, pipeline_config

PKG_ROOT = Path(__file__).resolve().parent.parent         
DEFAULT_CONFIG = PKG_ROOT / "config.yaml"


def load_cfg(path: str | Path | None = None, overrides: dict | None = None) -> Config:
    return load_config(path or DEFAULT_CONFIG, overrides)


def stage_cfg(cfg: Config, stage: str) -> Config:
    c = Config(copy.deepcopy(dict(cfg)), cfg.base)
    c["effort"] = cfg["effort"][stage]
    return c


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "x"


def norm_text(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "").lower()
    t = t.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                                   "–": "-", "—": "-"}))
    return " ".join(t.split())


class Vocab:
    def __init__(self, onto: Ontology | None = None):
        self.pcfg = pipeline_config()
        self.onto = onto or Ontology(pcfg=self.pcfg)
        self.base = self.pcfg["base_iri"]
        self.ns = self.onto.ns
        o = self.onto
        self.element_classes = [c for c in o.subclasses("Element") if c != "Element"]
        self.context_classes = o.subclasses("ApplicationContext", include_root=False)
        self.existing = {c: o.individuals(c) for c in self.context_classes}
        self.context_props = self._context_properties()
        self.stakeholders = o.individuals("Stakeholder")        # [(id, name)]: who can be affected by an incident
        self.domain, self.range = {}, {}
        for p in ("uses", "produces"):
            self.domain[p] = self._closure(o.g.value(o.iri(p), RDFS.domain))
            self.range[p] = self._closure(o.g.value(o.iri(p), RDFS.range))

    def _closure(self, node) -> set[str]:
        if node is None:
            return set(self.element_classes)
        union = self.onto.g.value(node, OWL.unionOf)
        roots = [self.onto.local(m) for m in Collection(self.onto.g, union)] if union is not None else [self.onto.local(node)]
        out = set()
        for r in roots:
            out |= set(self.onto.subclasses(r))
        return out

    def _context_properties(self) -> dict[str, tuple[str, str]]:
        """Context class -> (property, level), read from the ontology: the object property whose range is the class
        and that is a subproperty of hasContext. Level "workflow" for subproperties of hasApplicationContext
        (hasTask, ...), "system" for the others (hasDomain, ...)."""
        g, o = self.onto.g, self.onto

        def supers(p) -> set:
            return set(g.transitive_objects(p, RDFS.subPropertyOf))

        out = {}
        for p in g.subjects(RDF.type, OWL.ObjectProperty):
            ups = supers(p)
            if p in (o.iri("hasContext"), o.iri("hasApplicationContext")) or o.iri("hasContext") not in ups:
                continue
            rng = g.value(p, RDFS.range)
            if rng is None or o.local(rng) not in self.context_classes:
                continue
            level = "workflow" if o.iri("hasApplicationContext") in ups else "system"
            out[o.local(rng)] = (o.local(p), level)
        return out

    def context_property(self, cls: str) -> tuple[str, str]:
        """(property, level) used to attach a value of context class `cls` to a test system or workflow;
        classes without a specific property fall back to hasApplicationContext on the workflow."""
        return self.context_props.get(cls, ("hasApplicationContext", "workflow"))

    def existing_ids(self) -> list[str]:
        return sorted({i for vals in self.existing.values() for i, _ in vals})

    # ---------------------------------------------------------------- IRIs 
    def class_iri(self, local: str) -> str:
        return self.ns + local

    def context_iri(self, ctx: dict) -> str:
        if ctx.get("existing") and ctx["existing"] != "new":
            return self.ns + ctx["existing"]
        return f"{self.base}context/{slug(ctx['class'])}/{slug(ctx['value'])}"

    # ---------------------------------------------------------------- prompt blocks
    def element_classes_block(self) -> str:
        lines = []
        for c in self.element_classes:
            parents = sorted(self.onto.local(p) for p in self.onto.g.objects(self.onto.iri(c), RDFS.subClassOf)
                             if isinstance(p, URIRef))
            lines.append(f"- {c}" + (f" (a kind of {', '.join(parents)})" if parents else ""))
        return "\n".join(lines)

    def stakeholders_block(self) -> str:
        return ", ".join(f"`{i}` ({n})" if n else f"`{i}`" for i, n in self.stakeholders) or "no values yet (use `new`)"

    def context_values_block(self) -> str:
        lines = []
        for c in self.context_classes:
            vals = self.existing[c]
            lines.append(f"- {c}: " + (", ".join(f"`{i}` ({n})" if n else f"`{i}`" for i, n in vals) if vals
                                        else "no values yet (use `new`)"))
        return "\n".join(lines)


# -------------------------------------------------------------------- schema with per-call enums
def fill_schema(base: dict, *, element_classes: list[str], context_classes: list[str], existing_ids: list[str],
                risk_ids: list[str], support_ids: list[str] | None = None, limits: dict | None = None,
                stakeholder_ids: list[str] | None = None) -> dict:
    s = copy.deepcopy(base)
    p = s["properties"]
    if "affected_stakeholders" in p and stakeholder_ids is not None:
        p["affected_stakeholders"]["items"]["properties"]["existing"]["enum"] = list(stakeholder_ids) + ["new"]
    p["elements"]["items"]["properties"]["class"]["enum"] = list(element_classes)
    p["contexts"]["items"]["properties"]["class"]["enum"] = list(context_classes)
    p["contexts"]["items"]["properties"]["existing"]["enum"] = list(existing_ids) + ["new"]
    if "risks" in p:
        p["risks"]["items"]["properties"]["risk_id"]["enum"] = list(risk_ids) or ["none"]
    if "risk_id" in p:
        p["risk_id"]["enum"] = list(risk_ids)
    if support_ids is not None:
        p["support"]["items"]["enum"] = list(support_ids)
    for key, val in (limits or {}).items():
        if key in p and "maxItems" in p[key]:
            p[key]["maxItems"] = val
    return s


def api_schema(full: dict) -> dict:
    s = copy.deepcopy(full)
    for key in ("$schema", "$id", "title"):
        s.pop(key, None)

    def strip(node):
        if isinstance(node, dict):
            for k in ("maxItems", "minItems", "maxLength", "minLength", "pattern"):
                node.pop(k, None)
            for v in node.values():
                strip(v)
        elif isinstance(node, list):
            for v in node:
                strip(v)
    strip(s)
    return s


# -------------------------------------------------------------------- ontology checks on an answer
def check_structure(data: dict, vocab: Vocab, manifest_key: str) -> list[str]:
    errors = []
    ids = [e["id"] for e in data["elements"]]
    if len(ids) != len(set(ids)):
        errors.append("duplicate element ids")
    cls = {e["id"]: e["class"] for e in data["elements"]}
    for f in data["flows"]:
        if f["from"] not in cls or f["to"] not in cls:
            errors.append(f"flow {f['from']} {f['relation']} {f['to']}: unknown element id")
            continue
        if cls[f["from"]] not in vocab.domain[f["relation"]]:
            errors.append(f"flow {f['from']} {f['relation']} {f['to']}: {cls[f['from']]} cannot {f['relation']} "
                          f"(only {', '.join(sorted(vocab.domain[f['relation']]))})")
        if cls[f["to"]] not in vocab.range[f["relation"]]:
            errors.append(f"flow {f['from']} {f['relation']} {f['to']}: {cls[f['to']]} cannot be {f['relation']}d "
                          f"(only {', '.join(sorted(vocab.range[f['relation']]))})")
    mc = data.get(manifest_key, "")
    if mc and mc not in cls:
        errors.append(f"{manifest_key} {mc!r} is not an element id")
    for c in data["contexts"]:
        if c["existing"] != "new":
            valid = {i for i, _ in vocab.existing.get(c["class"], [])}
            if c["existing"] not in valid:
                errors.append(f"context {c['existing']!r} is not an existing {c['class']} value")
    return errors


def evidence_report(data: dict, source_text: str) -> tuple[int, int]:
    src = norm_text(source_text)
    quoted = list(data["elements"]) + list(data.get("affected_stakeholders") or [])
    with_ev = [e for e in quoted if e.get("evidence", "").strip()]
    found = sum(1 for e in with_ev if norm_text(e["evidence"]).strip(" .\"'") in src)
    return found, len(with_ev)


def element_text(data: dict, eid: str) -> str:
    """'role label (Class)', or 'Class' when the element has no label."""
    e = next((e for e in data["elements"] if e["id"] == eid), None)
    if e is None:
        return "?"
    return f"{e['label']} ({e['class']})" if e.get("label") else e["class"]


def structure_text(data: dict, mark: bool = True) -> str:
    """One part per process: 'inputs -> [process] -> outputs'. With mark, '[!]' follows the element where the risk
    shows up (manifest_condition of a motif, failure_point of a profile). ASCII only, so Excel shows it as written."""
    hot = (data.get("manifest_condition") or data.get("failure_point") or "") if mark else ""
    name = lambda i: element_text(data, i) + (" [!]" if i == hot else "")
    procs = list(dict.fromkeys(f["from"] for f in data["flows"]))
    parts = []
    for p in procs:
        ins = [name(f["to"]) for f in data["flows"] if f["from"] == p and f["relation"] == "uses"]
        outs = [name(f["to"]) for f in data["flows"] if f["from"] == p and f["relation"] == "produces"]
        parts.append((" + ".join(ins) + " -> " if ins else "") + f"[{name(p)}]" + (" -> " + " + ".join(outs) if outs else ""))
    linked = set(procs) | {f["to"] for f in data["flows"]}
    parts += [name(e["id"]) for e in data["elements"] if e["id"] not in linked]
    return "; ".join(parts)


def dumps(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)
