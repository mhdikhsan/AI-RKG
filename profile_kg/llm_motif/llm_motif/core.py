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

OUTPUT_GROUPS = {
    "profiles": ["profiles.jsonl", "raw_profiles.jsonl", "invalid_profiles.jsonl", "profile_log.csv"],
    "groups": ["groups.csv"],
    "motifs": ["motifs.jsonl", "invalid_motifs.jsonl", "motif_log.csv"],
    "check": ["check.csv", "extensions.csv", "accepted_motif_flags.csv"],
    "review": ["adjudication.csv", "review_status.csv", "new_stakeholder_proposals.csv"],   # plus review sheets
    "systems": ["incident_systems.ttl"],
    "evaluation": ["evaluation_motifs.csv", "evaluation_detections.csv", "evaluation_summary.json",
                   "test_incidents.csv"],
}
_GROUP_OF = {name: group for group, names in OUTPUT_GROUPS.items() for name in names}


def out_file(cfg: Config, name: str) -> Path:
    group = "review" if name.startswith("review_sheet") else _GROUP_OF.get(name)
    if group is None:
        raise KeyError(f"out_file: no output folder defined for {name!r} (add it to OUTPUT_GROUPS)")
    folder = Path(cfg.path("output_dir")) / group
    folder.mkdir(parents=True, exist_ok=True)
    return folder / name


def load_cfg(path: str | Path | None = None, overrides: dict | None = None) -> Config:
    return load_config(path or DEFAULT_CONFIG, overrides)


def stage_cfg(cfg: Config, stage: str) -> Config:
    c = Config(copy.deepcopy(dict(cfg)), cfg.base)
    c["effort"] = cfg["effort"][stage]
    if isinstance(cfg["model"], dict):
        c["model"] = cfg["model"][stage]
    return c


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "x"


def norm_text(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "").lower()
    t = t.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                                   "–": "-", "—": "-"}))
    return " ".join(t.split())


ARCH = "architectural-context-based"
APP = "application-context-based"


def level_of(value: str | None) -> str:
    return {"": ARCH, "general": ARCH, "specific": APP}.get(value or "", value)


CLASS_PARENT: dict[str, str] = {}


def class_chain(cls: str) -> list[str]:
    out = []
    while cls and cls != "Element" and cls not in out:
        out.append(cls)
        cls = CLASS_PARENT.get(cls, "")
    return out


def element_types(e: dict) -> list[str]:
    return [e["class"]] + [c for c in e.get("extra_classes") or [] if c != e["class"]]


def class_text(e: dict, chain: bool = False) -> str:
    main = " < ".join(class_chain(e["class"])) if chain and CLASS_PARENT else e["class"]
    return " + ".join([main] + element_types(e)[1:])


def parse_answer(text: str, schema: dict) -> dict:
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
        self.parents, self.ancestors = self._hierarchy()  # context value hierarchy
        desc = o.iri("description")
        self.grouping = {i for vals in self.existing.values() for i, _ in vals
                         if str(o.g.value(o.iri(i), desc) or "").startswith("Grouping node")}
        self.stakeholder_grouping = {i for i, _ in self.stakeholders
                                     if str(o.g.value(o.iri(i), desc) or "").startswith("Grouping node")}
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
        g, o = self.onto.g, self.onto
        parents, ancestors = {}, {}
        for s in set(g.subjects(SKOS.broader, None)):
            if isinstance(s, URIRef) and str(s).startswith(self.ns):
                parents[o.local(s)] = sorted(o.local(x) for x in g.objects(s, SKOS.broader))
                ancestors[o.local(s)] = {o.local(x) for x in g.transitive_objects(s, SKOS.broader) if x != s}
        return parents, ancestors

    def with_ancestors(self, value_id: str, broader: str = "") -> set[str]:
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
            if p == o.iri("hasContext") or o.iri("hasContext") not in ups:
                continue
            rng = g.value(p, RDFS.range)
            if rng is None or o.local(rng) not in self.context_classes:
                continue
            level = "system" if g.value(p, RDFS.domain) == o.iri("AISystem") else "workflow"
            out[o.local(rng)] = (o.local(p), level)
        return out

    def context_property(self, cls: str) -> tuple[str, str]:
        return self.context_props.get(cls, ("hasContext", "workflow"))

    def existing_ids(self) -> list[str]:
        return sorted({i for vals in self.existing.values() for i, _ in vals})

    def value_ids(self) -> list[str]:
        return [i for i in self.existing_ids() if i not in self.grouping]

    def branch_of(self, value_id: str) -> set[str]:
        return self.with_ancestors(value_id) & self.grouping

    #  IRIs 
    def class_iri(self, local: str) -> str:
        return self.ns + local

    def context_iri(self, ctx: dict) -> str:
        if ctx.get("existing") and ctx["existing"] != "new":
            return self.ns + ctx["existing"]
        return f"{self.base}context/{slug(ctx['class'])}/{slug(ctx['value'])}"

    #  prompt blocks
    def element_classes_block(self) -> str:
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
        return ", ".join(f"`{i}` ({n})" if n else f"`{i}`" for i, n in self.stakeholders
                         if i not in self.stakeholder_grouping) or "no values yet (use `new`)"

    def context_values_block(self) -> str:
        lines = []
        def show(i, n):
            up = self.parents.get(i)
            note = "; grouping node, only as `broader`" if i in self.grouping else ""
            return f"`{i}`" + (f" ({n}" if n else " (") + (f"; under {', '.join(up)}" if up else "") + note + ")"
        for c in self.context_classes:
            vals = self.existing[c]
            lines.append(f"- {c}: " + (", ".join(show(i, n) for i, n in vals) if vals else "no values yet (use `new`)"))
        return "\n".join(lines)


#  schema with per-call enums
def fill_schema(base: dict, *, element_classes: list[str], context_classes: list[str], existing_ids: list[str],
                risk_ids: list[str], support_ids: list[str] | None = None, limits: dict | None = None,
                stakeholder_ids: list[str] | None = None, value_ids: list[str] | None = None) -> dict:
    s = copy.deepcopy(base)
    p = s["properties"]
    if "affected_stakeholders" in p and stakeholder_ids is not None:
        p["affected_stakeholders"]["items"]["properties"]["existing"]["enum"] = list(stakeholder_ids) + ["new"]
    p["elements"]["items"]["properties"]["class"]["enum"] = list(element_classes)
    if "extra_classes" in p["elements"]["items"]["properties"]:
        p["elements"]["items"]["properties"]["extra_classes"]["items"]["enum"] = list(element_classes)
    p["contexts"]["items"]["properties"]["class"]["enum"] = list(context_classes)
    p["contexts"]["items"]["properties"]["existing"]["enum"] = list(value_ids or existing_ids) + ["new"]
    if "broader" in p["contexts"]["items"]["properties"]:  # parent of a new value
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


def drop_superclasses(data: dict, vocab: Vocab) -> dict:
    """Keep only most specific classes"""
    for e in data.get("elements") or []:
        types = list(dict.fromkeys(element_types(e)))
        if not e.get("extra_classes") or vocab.kind_of(e["class"]) in ("Process", "Agent"):
            continue
        keep = [a for a in types if not any(a != b and a in class_chain(b) for b in types)]
        e["class"], e["extra_classes"] = keep[0], keep[1:]
    return data


def fill_value_names(data: dict, vocab: Vocab) -> dict:
    """Give an existing context or stakeholder value with an empty `value` its vocabulary name. Part of
    normalise_answer, so cached answers get the names too (check_structure runs on fresh answers only)."""
    names = {i: n for vals in vocab.existing.values() for i, n in vals}
    for c in data.get("contexts") or []:
        if not c.get("value", "").strip() and c["existing"] != "new":
            c["value"] = names.get(c["existing"]) or c["existing"]
    st_names = dict(vocab.stakeholders)
    for s in data.get("affected_stakeholders") or []:
        if not s.get("value", "").strip() and s["existing"] != "new":
            s["value"] = st_names.get(s["existing"]) or s["existing"]
    return data


def normalise_answer(data: dict, vocab: Vocab) -> dict:
    """Applied to every answer, fresh or cached: most specific classes only, value names filled."""
    return fill_value_names(drop_superclasses(data, vocab), vocab)


#  ontology checks on an answer
def check_structure(data: dict, vocab: Vocab, manifest_key: str) -> list[str]:
    errors = []
    ids = [e["id"] for e in data["elements"]]
    if len(ids) != len(set(ids)):
        errors.append("duplicate element ids")
    # extra classes from other branches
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
    fill_value_names(data, vocab)
    for c in data.get("contexts") or []:
        if not c.get("value", "").strip() and c["existing"] == "new":
            errors.append(f"new {c['class']} value needs a short name in `value`")
    for s in data.get("affected_stakeholders") or []:
        if s["existing"] in vocab.stakeholder_grouping:
            errors.append(f"{s['existing']} is a grouping node, not a stakeholder value: choose a value under it")
        if not s.get("value", "").strip() and s["existing"] == "new":
            errors.append("new stakeholder needs a short name in `value`")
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
    # boxology rules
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
            if manifest_key == "failure_point" and "Infer" in class_chain(c):  # profiles: Infer applies a model to input data
                used = {vocab.kind_of(cls[f["to"]]) for f in data["flows"]
                        if f["from"] == eid and f["relation"] == "uses" and f["to"] in cls}
                for kind in ("Data", "Model"):
                    if kind not in used:
                        errors.append(f"process {eid} ({c}) is an Infer but uses no {kind}: every Infer applies a Model to "
                                      f"input Data; add an implied {kind} element labelled '{'input' if kind == 'Data' else 'model'} (unspecified)' "
                                      f"with empty evidence, or use a Transform if no model is applied")
        elif c in things and "linked" not in roles[eid]:
            errors.append(f"{eid} ({c}) is not used or produced by any process: data and models connect only through a process")
        elif c in agents and "participatedIn" not in roles[eid]:
            errors.append(f"agent {eid} ({c}) takes part in no process (participatedIn)")
    chain_risks = {r["risk_id"] for r in data.get("risks") or []}
    for c in data.get("risk_chain") or []:                # risk chain links
        if c["cause"] == c["effect"]:
            errors.append(f"risk_chain {c['cause']} -> {c['effect']}: a risk cannot lead to itself")
        elif not {c["cause"], c["effect"]} <= chain_risks:
            errors.append(f"risk_chain {c['cause']} -> {c['effect']}: both risks must be listed in `risks`")
    mc = data.get(manifest_key) or []
    for m in ([mc] if isinstance(mc, str) else mc):       # failure point or list
        if m and m not in cls:
            errors.append(f"{manifest_key} {m!r} is not an element id")
    if isinstance(mc, list) and len(mc) != len(set(mc)):
        errors.append(f"{manifest_key} lists an element twice")
    for c in data["contexts"]:
        valid = {i for i, _ in vocab.existing.get(c["class"], [])}
        if c["existing"] != "new":
            if c["existing"] not in valid:
                errors.append(f"context {c['existing']!r} is not an existing {c['class']} value")
        elif "broader" in c and c["broader"] not in valid:  # new value names parent
            errors.append(f"new {c['class']} value {c['value']!r} needs `broader`: an existing {c['class']} value it is a kind of")
        if c["existing"] in vocab.grouping:
            errors.append(f"{c['existing']} is a grouping node, not a value: choose a value under it")
    if manifest_key == "failure_point":  # profile only rules
        errors += profile_context_errors(data, vocab)
    return errors


def profile_context_errors(data: dict, vocab: Vocab) -> list[str]:
    errors = []
    tasks = [c["existing"] if c["existing"] != "new" else c["value"] for c in data["contexts"] if c["class"] == "Task"]
    # Task is optional (shapes.ttl: :hasTask has no minCount); at most one, the task of the failing workflow
    if len(tasks) > 1:
        errors.append(f"{len(tasks)} Task values ({', '.join(tasks)}): give at most one, the task of the workflow "
                      f"in which the failure shows up")
    per_branch = defaultdict(set)  # a set: a value under two branches (e.g. education) may be listed once per branch
    for c in data["contexts"]:
        if c["class"] != "Domain":
            continue
        new = c["existing"] == "new"
        for b in vocab.branch_of(c.get("broader", "") if new else c["existing"]):
            per_branch[b].add(c["value"] if new else c["existing"])
    for b, vals in sorted(per_branch.items()):
        if len(vals) > 1:
            errors.append(f"Domain: at most one value under {b}, the most specific one the text supports "
                          f"(got {', '.join(sorted(vals))})")
    return errors


LOADED_WORDS = ("adversarial", "malicious", "incorrect", "biased", "harmful", "fake", "poisoned", "toxic",
                "wrong", "faulty", "attack", "jailbreak", "injected", "manipulated", "unsafe", "erroneous")


def label_flags(answer: dict) -> list[str]:
    out = []
    for e in answer["elements"]:
        words = set(re.findall(r"[a-z]+", (e.get("label") or "").lower()))
        hit = sorted(w for w in LOADED_WORDS if w in words)
        if hit:
            out.append(f"{e['id']} '{e['label']}': {', '.join(hit)}")
    return out


def evidence_report(data: dict, source_text: str) -> tuple[int, int]:
    src = norm_text(source_text)
    quoted = list(data["elements"]) + list(data.get("affected_stakeholders") or []) + list(data.get("risk_chain") or [])
    with_ev = [e for e in quoted if e.get("evidence", "").strip()]
    found = sum(1 for e in with_ev if norm_text(e["evidence"]).strip(" .\"'") in src)
    return found, len(with_ev)


def located_at(data: dict) -> list[str]:
    if data.get("manifests_at"):
        return list(data["manifests_at"])
    if data.get("manifest_condition"):                 # older single location answers
        return [data["manifest_condition"]]
    return [data["failure_point"]] if data.get("failure_point") else []


def elements_text(data: dict, ids) -> str:
    return "; ".join(element_text(data, i) for i in ids)


def element_text(data: dict, eid: str, labels: bool = True) -> str:
    e = next((e for e in data["elements"] if e["id"] == eid), None)
    if e is None:
        return "?"
    return f"{e['label']} ({class_text(e)})" if labels and e.get("label") else class_text(e)


def structure_text(data: dict, mark: bool = True, labels: bool = True) -> str:
    hot = set(located_at(data)) if mark else set()
    name = lambda i: element_text(data, i, labels) + (" [!]" if i in hot else "")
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
