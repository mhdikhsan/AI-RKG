"""Application-context grouping on top of graph patterns (proposal, docs/grouping_redesign.md).

Step 1, abstraction (per profile): every application context value becomes the value plus its
broader values in the contexts.ttl hierarchy, stopping below the grouping nodes (ai_act_area,
economic_sector, ai_role, affected_group, which are too general to group on). Affected
stakeholders are a dimension like the context classes.

Step 2, grouping (inside one L2 group, graph pattern + risk):
- values every member has are the group's *shared context*: they describe it, they do not split it;
- the L3 groups are the closed sets of the remaining values that at least ``min_support`` members share.

Groups with exactly the same members as a group under a more specific pattern are marked
redundant: the more specific one says the same and more.
"""
from __future__ import annotations

from collections import defaultdict

DIMENSIONS = ["Domain", "Task", "DeploymentEnvironment", "AutonomyLevel", "RegulatoryContext",
              "LifecycleStage", "Stakeholder"]


class Contextualiser:
    def __init__(self, vocab, dimensions: list[str] | None = None):
        self.vocab = vocab
        self.dims = list(dimensions or DIMENSIONS)
        self.stop = set(vocab.grouping) | set(vocab.stakeholder_grouping)

    def up(self, value: str, broader: str = "") -> set[str]:
        return {v for v in self.vocab.with_ancestors(value, broader) if v not in self.stop}

    def items(self, answer: dict) -> frozenset[str]:
        out = set()
        for c in answer.get("contexts") or []:
            if c["class"] not in self.dims:
                continue
            known = c["existing"] if c["existing"] != "new" else ""
            out |= {f"{c['class']}={v}" for v in self.up(known, c.get("broader", "") if not known else "")}
        if "Stakeholder" in self.dims:
            for s in answer.get("affected_stakeholders") or []:
                known = s["existing"] if s["existing"] != "new" else ""
                out |= {f"Stakeholder={v}" for v in self.up(known)}
        return frozenset(out)

    def minimal(self, items) -> list[str]:
        """Items without those implied by a narrower item in the same set."""
        items = set(items)
        drop = set()
        for it in items:
            dim, v = it.split("=", 1)
            drop |= {f"{dim}={a}" for a in self.vocab.ancestors.get(v, set())}
        return sorted(items - drop)


def _closed_itemsets(sets: dict[str, frozenset], min_support: int) -> dict[frozenset, set[str]]:
    closed: set[frozenset] = set()
    for s in sets.values():
        if not s:
            continue
        new = {s} | {c & s for c in closed if c & s}
        closed |= new
    out = {}
    for c in closed:
        ids = {k for k, s in sets.items() if c <= s}
        if len(ids) >= min_support:
            out[c] = ids
    return out


def _below(l1: list[dict]) -> dict[str, set[str]]:
    """For each pattern id, every pattern id more specific than it (transitive children)."""
    parents = {r["group_id"]: set(r["parents"].split()) for r in l1}
    anc: dict[str, set[str]] = {}

    def ancestors(g: str) -> set[str]:
        if g not in anc:
            anc[g] = set()
            for p in parents.get(g, ()):
                anc[g] |= {p} | ancestors(p)
        return anc[g]

    below = defaultdict(set)
    for g in parents:
        for a in ancestors(g):
            below[a].add(g)
    return below


def application_groups(res: dict, profiles: list[dict], vocab, dimensions: list[str] | None = None,
                       min_support: int = 5, max_values: int | None = None, min_lift: float = 0.0) -> dict:
    """res: the result of graph_pattern.graph_groups. Adds shared context and redundancy to its L2
    groups and returns them with the L3 groups (pattern + risk + context).

    max_values: at most this many context values (after dropping implied broader ones) in one L3 group.
    min_lift: keep an L3 group only if its context is at least this many times more frequent among
    the incidents with the risk than among all incidents with the same pattern (the L1 group), i.e.
    the context goes with the risk, not just with the architecture."""
    ctx = Contextualiser(vocab, dimensions)
    items = {p["incident_id"]: ctx.items(p["answer"]) for p in profiles}
    below = _below(res["l1"])

    l2 = [dict(r) for r in res["l2"]]
    for r in l2:
        ms = r["incidents"].split()
        common = frozenset.intersection(*(items[m] for m in ms)) if ms else frozenset()
        r["shared_context"] = "; ".join(ctx.minimal(common))
        r["_common"] = common
    by_key = defaultdict(list)
    for r in l2:
        by_key[(r["risk_id"], r["incidents"])].append(r)
    for r in l2:
        twins = [o for o in by_key[(r["risk_id"], r["incidents"])] if o["parent"] in below[r["parent"]]]
        r["redundant_with"] = " ".join(sorted(o["group_id"] for o in twins))

    l1_members = {r["group_id"]: r["incidents"].split() for r in res["l1"]}
    l3 = []
    for r in l2:
        if r["redundant_with"]:
            continue  # the more specific pattern's L2 group carries the same incidents
        ms = r["incidents"].split()
        base = l1_members[r["parent"]]
        sets = {m: items[m] - r["_common"] for m in ms}
        for c, ids in sorted(_closed_itemsets(sets, min_support).items(),
                             key=lambda x: (-len(x[1]), len(x[0]), sorted(x[0]))):
            mini = ctx.minimal(c)
            if max_values and len(mini) > max_values:
                continue
            base_share = sum(1 for m in base if c <= items[m]) / len(base)
            lift = (len(ids) / len(ms)) / base_share if base_share else 0.0
            if lift < min_lift:
                continue
            l3.append({"group_id": f"{r['group_id']}/{'+'.join(mini)}", "level": "L3 graph+risk+context",
                       "parent": r["group_id"], "pattern": r["parent"], "risk_id": r["risk_id"],
                       "context": "; ".join(mini), "number_of_incidents": len(ids),
                       "share_of_parent": round(len(ids) / len(ms), 2),
                       "share_in_pattern": round(base_share, 2), "lift": round(lift, 2), "incidents": " ".join(sorted(ids)),
                       "_items": c})
    by_key3 = defaultdict(list)
    for r in l3:
        by_key3[(r["risk_id"], r["context"], r["incidents"])].append(r)
    for r in l3:
        twins = [o for o in by_key3[(r["risk_id"], r["context"], r["incidents"])] if o["pattern"] in below[r["pattern"]]]
        r["redundant_with"] = " ".join(sorted(o["group_id"] for o in twins))
    return {"contextualiser": ctx, "items": items, "l2": l2, "l3": l3}
