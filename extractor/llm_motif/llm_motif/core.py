from __future__ import annotations

import copy
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import jsonschema
from rdflib import OWL, RDF, RDFS, URIRef
from rdflib.namespace import SKOS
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


# element class hierarchy (filled by Vocab): class -> direct parent ("Element" for Data, Model, Process, Agent)
CLASS_PARENT: dict[str, str] = {}


def class_chain(cls: str) -> list[str]:
    """`cls` and its superclasses up to Data / Model / Process / Agent, e.g. Prediction -> [Prediction, Infer, Process]."""
    out = []
    while cls and cls != "Element" and cls not in out:
        out.append(cls)
        cls = CLASS_PARENT.get(cls, "")
    return out


def element_types(e: dict) -> list[str]:
    """All classes of an element: its main class and its extra classes (other branches of the same kind)."""
    return [e["class"]] + [c for c in e.get("extra_classes") or [] if c != e["class"]]


def class_text(e: dict, chain: bool = False) -> str:
    """'Image + PersonalData', or with chain=True 'Prediction < Infer < Process'."""
    main = " < ".join(class_chain(e["class"])) if chain and CLASS_PARENT else e["class"]
    return " + ".join([main] + element_types(e)[1:])


def parse_answer(text: str, schema: dict) -> dict:
    """JSON + schema check. Empty `issues` items are dropped; a schema error names the field it is in."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"invalid JSON: {e.msg}") from e
    if isinstance(data, dict) and isinstance(data.get("issues"), list):
        data["issues"] = [i for i in data["issues"] if not isinstance(i, str) or i.strip()]
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as e:
        where = "/".join(str(x) for x in e.absolute_path) or "(top level)"
        raise ValueError(f"schema violation at {where}: {e.message[:200]}") from e
    return data


class Vocab:
    def __init__(self, onto: Ontology | None = None):
        self.pcfg = pipeline_config()
        self.onto = onto or Ontology(pcfg=self.pcfg)
        self.base = self.pcfg["base_iri"]
        self.ns = self.onto.ns
        o = self.onto
        self.element_classes = [c for c in o.subclasses("Element") if c != "Element"]
        self.class_parent = {c: self._direct_parent(c) for c in self.element_classes}   # element class hierarchy
        self.class_comment = {c: " ".join(str(o.g.value(o.iri(c), RDFS.comment) or "").split()) for c in self.element_classes}
        CLASS_PARENT.clear()
        CLASS_PARENT.update(self.class_parent)
        self.context_classes = o.subclasses("ApplicationContext", include_root=False)
        self.existing = {c: o.individuals(c) for c in self.context_classes}
        self.context_props = self._context_properties()
        self.stakeholders = o.individuals("Stakeholder")
        self.parents, self.ancestors = self._hierarchy()     # context values: skos:broader (direct / transitive)
        self.domain, self.range = {}, {}
        for p in ("uses", "produces", "participatedIn"):
            self.domain[p] = self._closure(o.g.value(o.iri(p), RDFS.domain))
            self.range[p] = self._closure(o.g.value(o.iri(p), RDFS.range))

    def _direct_parent(self, cls: str) -> str:
        ups = sorted(self.onto.local(p) for p in self.onto.g.objects(self.onto.iri(cls), RDFS.subClassOf)
                     if isinstance(p, URIRef))
        return next((u for u in ups if u in self.element_classes or u == "Element"), "")

    def class_chain(self, cls: str) -> list[str]:
        return class_chain(cls)

    def kind_of(self, cls: str) -> str:
        """Data, Model, Process or Agent: the top element class above `cls`."""
        chain = class_chain(cls)
        return chain[-1] if chain else cls

    def _closure(self, node) -> set[str]:
        if node is None:
            return set(self.element_classes)
        union = self.onto.g.value(node, OWL.unionOf)
        roots = [self.onto.local(m) for m in Collection(self.onto.g, union)] if union is not None else [self.onto.local(node)]
        out = set()
        for r in roots:
            out |= set(self.onto.subclasses(r))
        return out

    def _hierarchy(self) -> tuple[dict[str, list[str]], dict[str, set[str]]]:
        """Context value hierarchy from contexts.ttl (skos:broader): value id -> direct parents, and -> all ancestors."""
        g, o = self.onto.g, self.onto
        parents, ancestors = {}, {}
        for s in set(g.subjects(SKOS.broader, None)):
            if isinstance(s, URIRef) and str(s).startswith(self.ns):
                parents[o.local(s)] = sorted(o.local(x) for x in g.objects(s, SKOS.broader))
                ancestors[o.local(s)] = {o.local(x) for x in g.transitive_objects(s, SKOS.broader) if x != s}
        return parents, ancestors

    def with_ancestors(self, value_id: str, broader: str = "") -> set[str]:
        """A context value with every broader value (its own, or the parent an LLM proposed for a new value)."""
        out = {value_id} if value_id else set()
        for v in ([value_id] if value_id else []) + ([broader] if broader else []):
            out |= {v} | self.ancestors.get(v, set())
        return out

    def _context_properties(self) -> dict[str, tuple[str, str]]:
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
        return self.context_props.get(cls, ("hasApplicationContext", "workflow"))

    def existing_ids(self) -> list[str]:
        return sorted({i for vals in self.existing.values() for i, _ in vals})

    #  IRIs 
    def class_iri(self, local: str) -> str:
        return self.ns + local

    def context_iri(self, ctx: dict) -> str:
        if ctx.get("existing") and ctx["existing"] != "new":
            return self.ns + ctx["existing"]
        return f"{self.base}context/{slug(ctx['class'])}/{slug(ctx['value'])}"

    #  prompt blocks
    def element_classes_block(self) -> str:
        """The element classes as a tree (indent = a kind of the class above), each with its definition."""
        children = defaultdict(list)
        for c in self.element_classes:
            children[self.class_parent.get(c, "")].append(c)
        lines = []

        def walk(c: str, depth: int) -> None:
            text = self.class_comment.get(c, "")
            lines.append("  " * depth + f"- {c}" + (f": {text}" if text else ""))
            for k in sorted(children.get(c, [])):
                walk(k, depth + 1)
        tops = [c for c in ("Data", "Model", "Process", "Agent") if c in self.element_classes]
        for c in tops + sorted(c for c in children.get("Element", []) if c not in tops):
            walk(c, 0)
        return "\n".join(lines)

    def stakeholders_block(self) -> str:
        return ", ".join(f"`{i}` ({n})" if n else f"`{i}`" for i, n in self.stakeholders) or "no values yet (use `new`)"

    def context_values_block(self) -> str:
        lines = []
        def show(i, n):
            up = self.parents.get(i)
            return f"`{i}`" + (f" ({n}" if n else " (") + (f"; under {', '.join(up)})" if up else ")")
        for c in self.context_classes:
            vals = self.existing[c]
            lines.append(f"- {c}: " + (", ".join(show(i, n) for i, n in vals) if vals else "no values yet (use `new`)"))
        return "\n".join(lines)


#  schema with per-call enums
def fill_schema(base: dict, *, element_classes: list[str], context_classes: list[str], existing_ids: list[str],
                risk_ids: list[str], support_ids: list[str] | None = None, limits: dict | None = None,
                stakeholder_ids: list[str] | None = None) -> dict:
    s = copy.deepcopy(base)
    p = s["properties"]
    if "affected_stakeholders" in p and stakeholder_ids is not None:
        p["affected_stakeholders"]["items"]["properties"]["existing"]["enum"] = list(stakeholder_ids) + ["new"]
    p["elements"]["items"]["properties"]["class"]["enum"] = list(element_classes)
    if "extra_classes" in p["elements"]["items"]["properties"]:
        p["elements"]["items"]["properties"]["extra_classes"]["items"]["enum"] = list(element_classes)
    p["contexts"]["items"]["properties"]["class"]["enum"] = list(context_classes)
    p["contexts"]["items"]["properties"]["existing"]["enum"] = list(existing_ids) + ["new"]
    if "broader" in p["contexts"]["items"]["properties"]:          # parent of a new value; empty for an existing one
        p["contexts"]["items"]["properties"]["broader"]["enum"] = list(existing_ids) + [""]
    if "risks" in p:
        p["risks"]["items"]["properties"]["risk_id"]["enum"] = list(risk_ids) or ["none"]
    if "risk_chain" in p:
        for side in ("cause", "effect"):
            p["risk_chain"]["items"]["properties"][side]["enum"] = list(risk_ids) or ["none"]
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


#  ontology checks on an answer
def check_structure(data: dict, vocab: Vocab, manifest_key: str) -> list[str]:
    errors = []
    ids = [e["id"] for e in data["elements"]]
    if len(ids) != len(set(ids)):
        errors.append("duplicate element ids")
    # extra classes: other branches of the same kind (e.g. TrainingData + Image + PersonalData); never a parent or
    # child of another class of the element, and none for a process or an agent (one class says what it does)
    for e in data["elements"]:
        extra = e.get("extra_classes") or []
        if not extra:
            continue
        kind = vocab.kind_of(e["class"])
        if kind in ("Process", "Agent"):
            errors.append(f"{e['id']} ({e['class']}): a {kind} element has one class only; leave extra_classes empty")
            continue
        types = element_types(e)
        for x in types[1:]:
            if x not in vocab.class_parent:
                errors.append(f"{e['id']}: unknown extra class {x!r}")
            elif vocab.kind_of(x) != kind:
                errors.append(f"{e['id']}: extra class {x} is not a kind of {kind} like {e['class']}")
        for a in types:
            for b in types:
                if a != b and a in class_chain(b):
                    errors.append(f"{e['id']}: {a} is a superclass of {b}; give only the more specific class {b}")
    # an existing context value or stakeholder may come back without its name: fill it in; a new one needs a name
    names = {i: n for vals in vocab.existing.values() for i, n in vals}
    for c in data.get("contexts") or []:
        if not c.get("value", "").strip():
            if c["existing"] == "new":
                errors.append(f"new {c['class']} value needs a short name in `value`")
            else:
                c["value"] = names.get(c["existing"]) or c["existing"]
    st_names = dict(vocab.stakeholders)
    for s in data.get("affected_stakeholders") or []:
        if not s.get("value", "").strip():
            if s["existing"] == "new":
                errors.append("new stakeholder needs a short name in `value`")
            else:
                s["value"] = st_names.get(s["existing"]) or s["existing"]
    cls = {e["id"]: e["class"] for e in data["elements"]}
    for f in data["flows"]:
        if f["from"] not in cls or f["to"] not in cls:
            errors.append(f"flow {f['from']} {f['relation']} {f['to']}: unknown element id")
            continue
        if cls[f["from"]] not in vocab.domain[f["relation"]]:
            errors.append(f"flow {f['from']} {f['relation']} {f['to']}: {cls[f['from']]} cannot be the subject of {f['relation']} "
                          f"(only {', '.join(sorted(vocab.domain[f['relation']]))})")
        if cls[f["to"]] not in vocab.range[f["relation"]]:
            errors.append(f"flow {f['from']} {f['relation']} {f['to']}: {cls[f['to']]} cannot be the object of {f['relation']} "
                          f"(only {', '.join(sorted(vocab.range[f['relation']]))})")
    # boxology: input -> process -> output. Every process uses and produces something; every data or model element is
    # used or produced by a process (never linked to another data/model directly); every agent takes part in a process.
    procs, things, agents = vocab.domain["uses"], vocab.range["uses"] | vocab.range["produces"], vocab.domain["participatedIn"]
    roles: dict[str, set] = {i: set() for i in cls}
    for f in data["flows"]:
        if f["from"] in cls and f["to"] in cls:
            roles[f["from"]].add(f["relation"])
            if f["relation"] in ("uses", "produces"):
                roles[f["to"]].add("linked")
    for eid, c in cls.items():
        if c in procs:
            missing = [r for r in ("uses", "produces") if r not in roles[eid]]
            if missing:
                errors.append(f"process {eid} ({c}) has no {' and no '.join(missing)} relation: every process needs "
                              f"an input (uses) and an output (produces)")
        elif c in things and "linked" not in roles[eid]:
            errors.append(f"{eid} ({c}) is not used or produced by any process: data and models connect only through a process")
        elif c in agents and "participatedIn" not in roles[eid]:
            errors.append(f"agent {eid} ({c}) takes part in no process (participatedIn)")
    chain_risks = {r["risk_id"] for r in data.get("risks") or []}
    for c in data.get("risk_chain") or []:                # profile: cause -> effect between its own risks
        if c["cause"] == c["effect"]:
            errors.append(f"risk_chain {c['cause']} -> {c['effect']}: a risk cannot lead to itself")
        elif not {c["cause"], c["effect"]} <= chain_risks:
            errors.append(f"risk_chain {c['cause']} -> {c['effect']}: both risks must be listed in `risks`")
    mc = data.get(manifest_key) or []
    for m in ([mc] if isinstance(mc, str) else mc):       # profile: one failure point; motif: a list
        if m and m not in cls:
            errors.append(f"{manifest_key} {m!r} is not an element id")
    if isinstance(mc, list) and len(mc) != len(set(mc)):
        errors.append(f"{manifest_key} lists an element twice")
    for c in data["contexts"]:
        valid = {i for i, _ in vocab.existing.get(c["class"], [])}
        if c["existing"] != "new":
            if c["existing"] not in valid:
                errors.append(f"context {c['existing']!r} is not an existing {c['class']} value")
        elif "broader" in c and c["broader"] not in valid:   # controlled vocabulary: a new value names its parent
            errors.append(f"new {c['class']} value {c['value']!r} needs `broader`: an existing {c['class']} value it is a kind of")
    return errors


def evidence_report(data: dict, source_text: str) -> tuple[int, int]:
    src = norm_text(source_text)
    quoted = list(data["elements"]) + list(data.get("affected_stakeholders") or []) + list(data.get("risk_chain") or [])
    with_ev = [e for e in quoted if e.get("evidence", "").strip()]
    found = sum(1 for e in with_ev if norm_text(e["evidence"]).strip(" .\"'") in src)
    return found, len(with_ev)


def located_at(data: dict) -> list[str]:
    """Element ids where the risk is located: a motif's manifests_at, or a profile's failure point."""
    if data.get("manifests_at"):
        return list(data["manifests_at"])
    if data.get("manifest_condition"):                 # motifs written before manifests_at became a list
        return [data["manifest_condition"]]
    return [data["failure_point"]] if data.get("failure_point") else []


def elements_text(data: dict, ids) -> str:
    return "; ".join(element_text(data, i) for i in ids)


def element_text(data: dict, eid: str) -> str:
    e = next((e for e in data["elements"] if e["id"] == eid), None)
    if e is None:
        return "?"
    return f"{e['label']} ({class_text(e)})" if e.get("label") else class_text(e)


def structure_text(data: dict, mark: bool = True) -> str:
    hot = set(located_at(data)) if mark else set()
    name = lambda i: element_text(data, i) + (" [!]" if i in hot else "")
    procs = list(dict.fromkeys(f["to"] if f["relation"] == "participatedIn" else f["from"] for f in data["flows"]))
    parts = []
    for p in procs:
        ins = [name(f["to"]) for f in data["flows"] if f["from"] == p and f["relation"] == "uses"]
        outs = [name(f["to"]) for f in data["flows"] if f["from"] == p and f["relation"] == "produces"]
        agents = [name(f["from"]) for f in data["flows"] if f["to"] == p and f["relation"] == "participatedIn"]
        proc = f"[{name(p)}" + (" with " + " + ".join(agents) if agents else "") + "]"
        parts.append((" + ".join(ins) + " -> " if ins else "") + proc + (" -> " + " + ".join(outs) if outs else ""))
    linked = set(procs) | {f["to"] for f in data["flows"]} | {f["from"] for f in data["flows"]}
    parts += [name(e["id"]) for e in data["elements"] if e["id"] not in linked]
    return "; ".join(parts)


def dumps(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)
