"""Architectural grouping by recurring connected sub-graphs (proposal, docs/grouping_redesign.md).

Each profile becomes a small labelled graph: one node per element, labelled with its BEAM anchor
and markers (``Data[PersonalData]``, see signature.Signer), one edge per flow (uses, produces,
participatedIn). Unlike the flow signature (a set of triples), nodes keep their identity, so a
pattern says *which* process uses and produces what.

A pattern P occurs in a profile G when P embeds in G: every pattern node maps to a different
element of G whose label is the same or more specific (Data matches Data[PersonalData]), and
every pattern edge is an edge of G between the mapped elements. Patterns are connected
sub-graphs, so a pattern can be any part of a profile, not only the whole of it.

Mining: every connected edge subset of every profile, with every generalisation of its node
labels, is a candidate; its members are the profiles it occurs in. This is exact for graphs this
small (profiles have at most ~8 edges). A pattern is *closed* when no larger or more specific
pattern has the same members; only closed patterns with enough support are kept, and a pattern
is the parent of another when it embeds in it.

This runs next to the existing ``group`` stage and does not change it.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations, permutations, product

from .signature import DEFAULTS, Signer, _general, risks_of

Edge = tuple[int, str, int]
PROCESS_ANCHORS = {"Train", "Engineer", "Generate", "Infer", "Transform", "Process"}


class Graph:
    """A labelled directed graph: labels[i] is node i's label, edges are (i, relation, j)."""

    __slots__ = ("labels", "edges", "names")

    def __init__(self, labels: list[str], edges: set[Edge], names: list[str] | None = None):
        self.labels, self.edges, self.names = labels, edges, names or [str(i) for i in range(len(labels))]


def profile_graph(signer: Signer, answer: dict) -> Graph:
    lab = signer.element_labels(answer)
    ids = [e["id"] for e in answer["elements"]]
    idx = {e: i for i, e in enumerate(ids)}
    edges = {(idx[f["from"]], f["relation"], idx[f["to"]]) for f in answer["flows"]
             if f["from"] in idx and f["to"] in idx}
    return Graph([lab[e] for e in ids], edges, ids)


def merge_twins(g: Graph) -> Graph:
    """Merge elements that are exact twins: the same label and exactly the same connections (e.g. two
    Data[PersonalData] inputs of one Infer). How many such elements a profile lists is a matter of
    wording, not of structure."""
    labels, edges = list(g.labels), set(g.edges)
    merged = True
    while merged:
        merged, seen = False, {}
        for i, lab in enumerate(labels):
            if lab is None:
                continue
            key = (lab, frozenset((r, a) for a, r, b in edges if b == i),
                   frozenset((r, b) for a, r, b in edges if a == i))
            if key in seen:
                labels[i], merged = None, True
                edges = {e for e in edges if i not in (e[0], e[2])}
                break
            seen[key] = i
    keep = [i for i, lab in enumerate(labels) if lab is not None]
    new = {old: n for n, old in enumerate(keep)}
    return Graph([labels[i] for i in keep], {(new[a], r, new[b]) for a, r, b in edges}, [g.names[i] for i in keep])


def anchor(label: str) -> str:
    return label.split("[", 1)[0]


def _marks(label: str) -> int:
    return label.count(",") + 1 if "[" in label else 0


# --- canonical form ------------------------------------------------------------------------------

def canon(labels: list[str], edges: set[Edge]) -> tuple:
    """A code that is equal for two graphs exactly when they are isomorphic (labels included)."""
    n = len(labels)
    out = defaultdict(list)
    inn = defaultdict(list)
    for a, r, b in edges:
        out[a].append((r, b))
        inn[b].append((r, a))
    color = list(labels)
    for _ in range(3):  # colour refinement: a node's colour includes its neighbours' colours
        color = [repr((color[i], sorted((r, color[b]) for r, b in out[i]), sorted((r, color[a]) for r, a in inn[i])))
                 for i in range(n)]
    groups = defaultdict(list)
    for i in range(n):
        groups[color[i]].append(i)
    keys = sorted(groups)
    best = None
    for perm in product(*(permutations(groups[k]) for k in keys)):
        order = [i for block in perm for i in block]
        pos = {v: k for k, v in enumerate(order)}
        code = (tuple(labels[i] for i in order), tuple(sorted((pos[a], r, pos[b]) for a, r, b in edges)))
        if best is None or code < best:
            best = code
    return best


def from_canon(code: tuple) -> Graph:
    labels, edges = code
    return Graph(list(labels), set(edges), [f"p{i + 1}" for i in range(len(labels))])


# --- embedding -----------------------------------------------------------------------------------

def embeds(p: Graph, g: Graph) -> dict[int, int] | None:
    """A mapping of p's nodes to distinct nodes of g with the same or a more specific label that
    keeps every edge of p, or None."""
    cand = {i: [j for j in range(len(g.labels)) if p.labels[i] in _general(g.labels[j])] for i in range(len(p.labels))}
    if any(not c for c in cand.values()):
        return None
    order = sorted(cand, key=lambda i: len(cand[i]))
    pe = list(p.edges)

    def ok(m: dict[int, int]) -> bool:
        return all((m[a], r, m[b]) in g.edges for a, r, b in pe if a in m and b in m)

    def go(k: int, m: dict[int, int], used: set[int]):
        if k == len(order):
            return dict(m)
        i = order[k]
        for j in cand[i]:
            if j in used:
                continue
            m[i] = j
            used.add(j)
            if ok(m):
                r = go(k + 1, m, used)
                if r is not None:
                    return r
            used.discard(j)
            del m[i]
        return None

    return go(0, {}, set())


# --- mining --------------------------------------------------------------------------------------

def _connected(edges: tuple[Edge, ...]) -> bool:
    nodes = {a for a, _, b in edges} | {b for a, _, b in edges}
    seen, todo = set(), [next(iter(nodes))]
    while todo:
        x = todo.pop()
        if x in seen:
            continue
        seen.add(x)
        todo += [b for a, _, b in edges if a == x] + [a for a, _, b in edges if b == x]
    return seen == nodes


GENERATE_ANCHORS = {"Train", "Engineer", "Generate"}


def well_formed(labels: list[str], edges: set[Edge]) -> bool:
    """The minimum a pattern must show of each process (BEAM): it uses at least one Data and produces
    at least one Data (a Model for Train/Engineer/Generate, which produce models), and an Infer also
    uses a Model."""
    for i, lab in enumerate(labels):
        a = anchor(lab)
        if a not in PROCESS_ANCHORS:
            continue
        ins = {anchor(labels[b]) for x, r, b in edges if x == i and r == "uses"}
        outs = {anchor(labels[b]) for x, r, b in edges if x == i and r == "produces"}
        if "Data" not in ins or ("Model" if a in GENERATE_ANCHORS else "Data") not in outs:
            return False
        if a == "Infer" and "Model" not in ins:
            return False
    return True


def subpatterns(g: Graph, require_io: bool = False) -> set[tuple]:
    """Canonical codes of every connected sub-graph of g, with every generalisation of its labels.
    With require_io, only sub-graphs that are well_formed."""
    codes = set()
    es = sorted(g.edges)
    for k in range(1, len(es) + 1):
        for sub in combinations(es, k):
            if not _connected(sub):
                continue
            nodes = sorted({a for a, _, b in sub} | {b for a, _, b in sub})
            loc = {v: i for i, v in enumerate(nodes)}
            le = {(loc[a], r, loc[b]) for a, r, b in sub}
            if require_io and not well_formed([g.labels[v] for v in nodes], le):
                continue  # generalising labels keeps anchors, so it cannot make a sub-graph well formed
            for labels in product(*(_general(g.labels[v]) for v in nodes)):
                codes.add(canon(list(labels), le))
    return codes


def closed_graph_patterns(graphs: dict[str, Graph], min_support: int,
                          require_io: bool = False) -> dict[tuple, set[str]]:
    members: dict[tuple, set[str]] = defaultdict(set)
    for iid, g in graphs.items():
        for c in subpatterns(g, require_io):
            members[c].add(iid)
    frequent = {c: ids for c, ids in members.items() if len(ids) >= min_support}
    by_set: dict[frozenset, list[tuple]] = defaultdict(list)
    for c, ids in frequent.items():
        by_set[frozenset(ids)].append(c)
    closed = {}
    for ids, codes in by_set.items():
        # largest and most specific first; keep a pattern unless a kept one with the same members contains it
        codes.sort(key=lambda c: (-len(c[1]), -len(c[0]), -sum(map(_marks, c[0])), c))
        kept: list[Graph] = []
        for c in codes:
            p = from_canon(c)
            if not any(embeds(p, q) for q in kept):
                kept.append(p)
                closed[c] = set(ids)
    return closed


def graph_hierarchy(patterns: dict[tuple, set[str]]) -> dict[tuple, list[tuple]]:
    """Direct parents: patterns that embed in this one (and so have a superset of its members),
    with no other such pattern in between."""
    gs = {c: from_canon(c) for c in patterns}
    below = {c: [d for d in patterns if d != c and patterns[c] <= patterns[d] and embeds(gs[d], gs[c])]
             for c in patterns}
    return {c: [d for d in ds if not any(d in below[e] for e in ds if e != d)] for c, ds in below.items()}


def fmt_graph(g: Graph, names: list[str] | None = None) -> str:
    """One clause per process: 'p2 Infer: uses p3 Data[PersonalData], ...; produces ...; by ...'.
    Shared node ids show how steps connect."""
    nm = names or g.names
    tag = lambda i: f"{nm[i]} {g.labels[i]}"
    procs = [i for i in range(len(g.labels)) if anchor(g.labels[i]) in PROCESS_ANCHORS]
    parts = []
    for p in procs:
        bits = []
        for rel, word in (("uses", "uses"), ("produces", "produces")):
            xs = sorted(b for a, r, b in g.edges if a == p and r == rel)
            if xs:
                bits.append(f"{word} " + ", ".join(tag(x) for x in xs))
        ags = sorted(a for a, r, b in g.edges if b == p and r == "participatedIn")
        if ags:
            bits.append("by " + ", ".join(tag(x) for x in ags))
        parts.append(f"{tag(p)}: " + "; ".join(bits))
    rest = [(a, r, b) for a, r, b in g.edges if a not in procs and b not in procs]
    parts += [f"{tag(a)} {r} {tag(b)}" for a, r, b in sorted(rest)]
    return " | ".join(parts)


def graph_groups(profiles: list[dict], vocab, settings: dict | None = None, min_support: int = 5,
                 risk_min_support: int | None = None, require_io: bool = False) -> dict:
    s = {**DEFAULTS, **(settings or {})}
    signer = Signer(vocab, s)
    graphs = {p["incident_id"]: profile_graph(signer, p["answer"]) for p in profiles}
    risks = {p["incident_id"]: risks_of(p["answer"]) for p in profiles}
    n = len(graphs)
    pats = closed_graph_patterns(graphs, min_support, require_io)
    parents = graph_hierarchy(pats)
    order = sorted(pats, key=lambda c: (len(c[1]), -len(pats[c]), c))
    ids = {c: f"G-{i + 1:03d}" for i, c in enumerate(order)}
    l1 = []
    for c in order:
        members = sorted(pats[c])
        share = len(members) / n if n else 0
        rc = defaultdict(int)
        for m in members:
            for r in risks[m]:
                rc[r] += 1
        g = from_canon(c)
        l1.append({"group_id": ids[c], "level": "L1 graph", "nodes": len(c[0]), "edges": len(c[1]),
                   "processes": sum(anchor(x) in PROCESS_ANCHORS for x in c[0]), "pattern": fmt_graph(g),
                   "parents": " ".join(sorted(ids[d] for d in parents[c])),
                   "number_of_incidents": len(members), "share": round(share, 3),
                   "too_generic": share > float(s["max_share"]),
                   "risks": "; ".join(f"{r} ({k})" for r, k in sorted(rc.items(), key=lambda x: (-x[1], x[0]))),
                   "incidents": " ".join(members), "_code": c})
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
                l2.append({"group_id": f"{row['group_id']}/{r}", "level": "L2 graph+risk", "parent": row["group_id"],
                           "risk_id": r, "number_of_incidents": len(ms), "incidents": " ".join(sorted(ms))})
    return {"signer": signer, "graphs": graphs, "l1": l1, "l2": l2, "profiles": n}
