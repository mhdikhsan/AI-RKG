"""Architectural grouping by flow signature (proposal, docs/grouping_redesign.md sections 5 and 6.6).

Each profile becomes a *flow signature*: one triple (from, relation, to) per flow, where every element
is reduced to a BEAM anchor plus the markers it carries, e.g. ``Data[PersonalData]``.

Groups are the *closed* triple sets shared by at least ``min_support`` profiles (L1, structure).
A profile belongs to a group when its signature contains the group's set, the same containment
rule the motif check uses. A smaller set is the parent of a larger one. L1 groups are then split
by every risk their members name (L2, structure + risk).

This runs next to the existing ``group`` stage and does not change it.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from typing import Iterable

from rdflib import RDFS, URIRef

from llm_profile.core import element_types

CONF_RANK = {"high": 0, "medium": 1, "low": 2}   # as in stages.py

Triple = tuple[str, str, str]

DEFAULTS = {
    "anchors": ["Train", "Engineer", "Generate", "Infer", "Transform", "Process", "Model", "Agent", "Data"],
    "markers": ["PersonalData", "ConfidentialData", "GenerativeModel", "PretrainedModel", "AIAgent",
                "ToolInvocation", "Retrieval"],
    "marker_aliases": {"SystemPrompt": "ConfidentialData", "Credential": "ConfidentialData", "LLM": "GenerativeModel"},
    "max_share": 0.3,
}

# marker -> its broader marker (opt-in, setting "marker_parents"; empty for the AIRKG settings), e.g.
# SpecialCategoryPersonalData -> SensitivePersonalData -> PersonalData. A label carries only the most
# specific marker of such a chain, and a broader one matches it (subsumption), so a pattern with
# Data[PersonalData] contains an element labelled Data[SpecialCategoryPersonalData].
# Module level because _general() is shared by signature and graph_pattern; set by Signer().
MARKER_PARENTS: dict[str, str] = {}


class Signer:
    """Reduces element classes to ``Anchor[markers]`` using the ontology's class hierarchy."""

    def __init__(self, vocab, settings: dict | None = None):
        s = {**DEFAULTS, **(settings or {})}
        self.onto = vocab.onto
        self.anchors = list(s["anchors"])
        self.markers = list(s["markers"])
        self.aliases = dict(s.get("marker_aliases") or {})
        MARKER_PARENTS.clear()
        MARKER_PARENTS.update(s.get("marker_parents") or {})
        known = set(vocab.element_classes) | {"Element"}
        # markers not (yet) in the ontology only match through an alias
        self.missing = sorted(m for m in self.markers if m not in known)
        self._sup: dict[str, set[str]] = {}

    def supers(self, cls: str) -> set[str]:
        if cls not in self._sup:
            o = self.onto
            self._sup[cls] = {cls} | {o.local(x) for x in o.g.transitive_objects(o.iri(cls), RDFS.subClassOf)
                                      if isinstance(x, URIRef)}
        return self._sup[cls]

    def label(self, classes: Iterable[str]) -> str:
        sup = set().union(*(self.supers(c) for c in classes)) if classes else set()
        sup |= {self.aliases[c] for c in list(sup) if c in self.aliases}
        anchor = next((a for a in self.anchors if a in sup), "Element")
        marks = [m for m in self.markers if m in sup]
        implied = {a for m in marks for a in _broader(m)}
        marks = [m for m in marks if m not in implied]  # only the most specific marker of a chain
        return f"{anchor}[{','.join(marks)}]" if marks else anchor

    def element_labels(self, answer: dict) -> dict[str, str]:
        return {e["id"]: self.label(element_types(e)) for e in answer["elements"]}

    def signature(self, answer: dict) -> frozenset[Triple]:
        """The flow triples of a profile, closed under generalisation: a triple with markers also
        stands for every version with fewer markers (Data[PersonalData] is also a Data)."""
        lab = self.element_labels(answer)
        return expand((lab[f["from"]], f["relation"], lab[f["to"]])
                      for f in answer["flows"] if f["from"] in lab and f["to"] in lab)


def _broader(marker: str) -> list[str]:
    out, m = [], MARKER_PARENTS.get(marker)
    while m and m not in out:
        out.append(m)
        m = MARKER_PARENTS.get(m)
    return out


def _general(label: str) -> list[str]:
    """The label and every version with fewer markers: A[x,y] -> A[x,y], A[x], A[y], A.
    With marker parents, a marker may also be replaced by a broader one:
    Data[SpecialCategoryPersonalData] -> also Data[SensitivePersonalData], Data[PersonalData], Data."""
    if "[" not in label:
        return [label]
    anchor, marks = label[:-1].split("[", 1)
    ms = marks.split(",")
    out = []
    for k in range(len(ms) + 1):
        out += [f"{anchor}[{','.join(c)}]" if c else anchor for c in combinations(ms, k)]
    if not any(MARKER_PARENTS.get(m) for m in ms):
        return out
    from itertools import product
    seen = dict.fromkeys(out)
    for choice in product(*([m, *_broader(m), None] for m in ms)):
        c = [m for m in choice if m]
        seen.setdefault(f"{anchor}[{','.join(c)}]" if c else anchor)
    return list(seen)


def expand(triples: Iterable[Triple]) -> frozenset[Triple]:
    return frozenset((a, r, b) for x, r, y in triples for a in _general(x) for b in _general(y))


def _more_specific(t: Triple, u: Triple) -> bool:
    """True when t is a strictly more specific version of u."""
    return t != u and t[1] == u[1] and u[0] in _general(t[0]) and u[2] in _general(t[2])


def minimal(pattern: Iterable[Triple]) -> list[Triple]:
    """The pattern without the triples another of its triples already implies."""
    ps = list(pattern)
    return sorted(t for t in ps if not any(_more_specific(u, t) for u in ps))


def closed_patterns(sigs: dict[str, frozenset], min_support: int) -> dict[frozenset, set[str]]:
    """All closed triple sets (non-empty intersections of profile signatures) with their members.

    A set is closed when no larger set has the same members; these are exactly the intersections
    of some profiles' signatures. Members are every profile whose signature contains the set."""
    closed: set[frozenset] = set()
    for s in sigs.values():
        if not s:
            continue
        new = {s}
        for c in closed:
            i = c & s
            if i:
                new.add(i)
        closed |= new
    out = {}
    for c in closed:
        ids = {k for k, s in sigs.items() if c <= s}
        if len(ids) >= min_support:
            out[c] = ids
    return out


def hierarchy(patterns: Iterable[frozenset]) -> dict[frozenset, list[frozenset]]:
    """Direct parents of every pattern: the largest proper subsets among the patterns."""
    ps = list(patterns)
    parents = {}
    for p in ps:
        subs = [q for q in ps if q < p]
        parents[p] = [q for q in subs if not any(q < r for r in subs)]
    return parents


def risks_of(answer: dict) -> list[str]:
    rs = sorted(enumerate(answer.get("risks") or []), key=lambda x: (CONF_RANK[x[1]["confidence"]], x[0]))
    return [r["risk_id"] for _, r in rs]


def fmt(p: Iterable[Triple]) -> str:
    """A pattern or signature for reading: only its most specific triples."""
    return "; ".join(f"{a} {rel} {b}" for a, rel, b in minimal(p))


def signature_groups(profiles: list[dict], vocab, settings: dict | None = None, min_support: int = 5,
                     risk_min_support: int | None = None) -> dict:
    """Group profiles by flow signature.

    profiles: dicts with ``incident_id`` and ``answer`` (the profile JSON).
    Returns signatures, L1 groups (structure) with parents, and L2 groups (structure + risk)."""
    s = {**DEFAULTS, **(settings or {})}
    signer = Signer(vocab, s)
    sigs = {p["incident_id"]: signer.signature(p["answer"]) for p in profiles}
    risks = {p["incident_id"]: risks_of(p["answer"]) for p in profiles}
    n = len(sigs)
    pats = closed_patterns(sigs, min_support)
    parents = hierarchy(pats)
    order = sorted(pats, key=lambda p: (len(p), -len(pats[p]), fmt(p)))
    ids = {p: f"S-{i + 1:03d}" for i, p in enumerate(order)}
    l1 = []
    for p in order:
        members = sorted(pats[p])
        share = len(members) / n if n else 0
        risk_count = defaultdict(int)
        for m in members:
            for r in risks[m]:
                risk_count[r] += 1
        l1.append({"group_id": ids[p], "level": "L1 structure", "size": len(minimal(p)), "pattern": fmt(p),
                   "parents": " ".join(sorted(ids[q] for q in parents[p])),
                   "number_of_incidents": len(members), "share": round(share, 3),
                   "too_generic": share > float(s["max_share"]),
                   "risks": "; ".join(f"{r} ({c})" for r, c in sorted(risk_count.items(), key=lambda x: (-x[1], x[0]))),
                   "incidents": " ".join(members)})
    rmin = risk_min_support or min_support
    l2 = []
    for row in l1:
        if row["too_generic"]:
            continue
        by_risk = defaultdict(list)
        for m in row["incidents"].split():
            for r in risks[m]:
                by_risk[r].append(m)
        for r, ms in sorted(by_risk.items(), key=lambda x: (-len(x[1]), x[0])):
            if len(ms) >= rmin:
                l2.append({"group_id": f"{row['group_id']}/{r}", "level": "L2 structure+risk", "parent": row["group_id"],
                           "risk_id": r, "number_of_incidents": len(ms), "incidents": " ".join(sorted(ms))})
    return {"signer": signer, "signatures": sigs, "l1": l1, "l2": l2, "profiles": n}
