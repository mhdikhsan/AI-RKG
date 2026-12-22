"""Grouping by whole systems (profile_kg/docs/kg_construction.md, step 2).

Every profile is lifted as a whole:
- architecture: the full workflow graph with each element reduced to its BEAM anchor plus markers
  (``Data[PersonalData]``), or to the anchor alone with ``markers=False``;
- application: the full set of context values (all dimensions, affected stakeholders included).

Each distinct lifted system is a candidate group; nothing is mined from inside a system. System B
is a member of the group of system A when B contains A's complete description:
- architecture: A's graph embeds in B's (each node of A to a different element of B with the same
  or a more specific label, e.g. Data matches Data[PersonalData]; every edge of A present in B);
  B may have more elements and steps;
- application: every context value of A is in B, as the same value or a narrower one.

Three branches: architecture only, application only, and both (combination). Each candidate is
then split by risk: a group is (lifted system, one risk), with the members that name that risk.
Only risks of the defining systems are used, so a group's description always comes from an
incident that shows the risk itself.
A group is the parent of another when its system is contained in the other's.
"""
from __future__ import annotations

from collections import defaultdict

from .application import Contextualiser
from .graph_pattern import Graph, anchor, canon, embeds, fmt_graph, from_canon, merge_twins, profile_graph
from .signature import Signer, risks_of

BRANCHES = ("architecture", "application", "combination")


def lift_graph(g: Graph) -> Graph:
    return Graph([anchor(x) for x in g.labels], set(g.edges), g.names)


def whole_system_groups(profiles: list[dict], vocab, settings: dict | None = None, min_support: int = 3,
                        dimensions: list[str] | None = None, markers: bool = True, explicit: bool = False,
                        risk_support: int | None = None, twins: bool = True) -> dict:
    """explicit: a group's incidents are the defining profiles (whose whole system is the pattern) that
    name the risk; members that only contain the pattern are counted as support, not as incidents.
    risk_support: incidents a risk needs within a system (default min_support); with 1, every risk an
    explicit incident names is kept for each system that has at least min_support members.
    twins: merge elements with the same label and the same connections before lifting (default)."""
    risk_support = min_support if risk_support is None else risk_support
    signer = Signer(vocab, settings)
    ctx = Contextualiser(vocab, dimensions)
    ids = [p["incident_id"] for p in profiles]
    graph = {p["incident_id"]: profile_graph(signer, p["answer"]) for p in profiles}
    if not markers:
        graph = {i: lift_graph(g) for i, g in graph.items()}
    if twins:
        graph = {i: merge_twins(g) for i, g in graph.items()}
    items = {p["incident_id"]: ctx.items(p["answer"]) for p in profiles}  # values plus broader values
    stated = {i: frozenset(ctx.minimal(items[i])) for i in ids}            # the values as stated
    risks = {p["incident_id"]: risks_of(p["answer"]) for p in profiles}

    # candidates: distinct lifted systems per branch
    arch_code = {i: canon(graph[i].labels, graph[i].edges) for i in ids}
    keys = {
        "architecture": {i: arch_code[i] for i in ids},
        "application": {i: stated[i] for i in ids},
        "combination": {i: (arch_code[i], stated[i]) for i in ids},
    }
    arch_in = {}  # (code of A, B) -> does A's graph embed in B's

    def arch_contains(code, b) -> bool:
        if (code, b) not in arch_in:
            arch_in[(code, b)] = embeds(from_canon(code), graph[b]) is not None
        return arch_in[(code, b)]

    def matches(branch: str, key, b: str) -> bool:
        if branch == "architecture":
            return arch_contains(key, b)
        if branch == "application":
            return key <= items[b]
        return arch_contains(key[0], b) and key[1] <= items[b]

    out = {}
    for branch in BRANCHES:
        defined_by = defaultdict(list)
        for i in ids:
            empty = (not graph[i].labels if branch != "application" else False) or \
                    (not stated[i] if branch != "architecture" else False)
            if not empty:  # an empty description is contained in every system: it defines no group
                defined_by[keys[branch][i]].append(i)
        cands = []
        for key, owners in defined_by.items():
            members = sorted(b for b in ids if matches(branch, key, b))
            cands.append({"key": key, "defined_by": sorted(owners), "members": members})
        cands.sort(key=lambda c: (-len(c["members"]), c["defined_by"][0]))
        for n, c in enumerate(cands):
            c["id"] = f"{branch[:2].upper()}-{n + 1:03d}"
        # X contains Y's description  <=>  X's defining system is a member of Y
        # parents of c: systems contained in c's (more members), with none in between
        for c in cands:
            rep = c["defined_by"][0]
            ups = [d for d in cands if d is not c and rep in d["members"] and len(d["members"]) > len(c["members"])]
            c["parents"] = sorted(d["id"] for d in ups
                                  if not any(e is not d and e["defined_by"][0] in d["members"]
                                             and len(e["members"]) < len(d["members"]) for e in ups))
        groups = []
        for c in cands:
            by_risk = defaultdict(list)
            for m in c["members"]:
                for r in risks[m]:
                    by_risk[r].append(m)
            own = {r for d in c["defined_by"] for r in risks[d]}  # risks of the systems that define the group
            for r, ms in sorted(by_risk.items(), key=lambda x: (-len(x[1]), x[0])):
                exp = [d for d in c["defined_by"] if r in risks[d]]  # explicit: the whole system is the pattern
                inc = exp if explicit else ms
                if len(c["members"]) >= min_support and len(inc) >= risk_support and r in own:
                    groups.append({"group_id": f"{c['id']}/{r}", "branch": branch, "system": c["id"],
                                   "risk_id": r, "number_of_incidents": len(inc),
                                   "system_members": len(c["members"]), "defining_profiles": len(c["defined_by"]),
                                   "members_naming_risk": len(ms), "explicit_incidents": " ".join(sorted(exp)), "basis": "defining" if explicit else "members",
                                   "incidents": " ".join(sorted(inc))})
        # same incidents and risk as a group of a more specific system: that one says more
        sig = defaultdict(list)
        for gr in groups:
            sig[(gr["risk_id"], gr["incidents"])].append(gr)
        cid = {c["id"]: c for c in cands}
        for gr in groups:
            mine = cid[gr["system"]]
            twins = [o for o in sig[(gr["risk_id"], gr["incidents"])] if o is not gr
                     and cid[o["system"]]["defined_by"][0] in mine["members"]      # o's system contains mine
                     and mine["defined_by"][0] not in cid[o["system"]]["members"]]  # and says more
            gr["redundant_with"] = " ".join(sorted(o["group_id"] for o in twins))
        out[branch] = {"candidates": cands, "groups": groups}
    return {"graph": graph, "items": items, "stated": stated, "risks": risks, "branches": out,
            "contextualiser": ctx}


def describe(branch: str, key, ctx: Contextualiser) -> str:
    if branch == "architecture":
        return fmt_graph(from_canon(key))
    if branch == "application":
        return "; ".join(sorted(key))
    return fmt_graph(from_canon(key[0])) + "  ||  " + "; ".join(sorted(key[1]))
