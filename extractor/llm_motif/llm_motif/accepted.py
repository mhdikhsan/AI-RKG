"""Review state in staging/.

Continuous review as an event log.

Source of truth (both in staging/, append-only):
  review_votes.csv     every vote ever cast: (kind, item, version, reviewer, role, decision, time, evidence, ...)
  motif_versions.jsonl every reviewed version of a motif (content is never changed; a change is a new version)

Everything else is derived by a deterministic status function and rewritten on every `apply`:
staging/accepted_motifs.ttl (the reviewed knowledge as RDF), deprecations, rejections, the adjudication worklist.

Status of an item (kind, item) at its current version v and current evidence E, with quorum q and threshold θ:
  1. per reviewer, the latest vote on v counts (reviewers may change their mind);
     a reject vote is void once E holds incidents the voter did not see (new evidence reopens the item);
  2. the latest adjudicator vote on v, if newer than every counted reviewer vote, decides;
  3. else n counted votes, a accept, j reject:  n < q -> pending;  a/n >= θ -> accepted;
     j/n >= θ -> rejected;  otherwise contested.
Hysteresis: an item that is active (in the KG) stays active while its own version is merely contested.
An item that was active and is not any more stays in the KG as deprecated (never deleted).

staging/accepted_motifs.ttl is DERIVED: `derive()` rewrites it from the review log on every apply (motifs were
already reviewed, so they are written as RDF directly). Do not edit it by hand; a change goes through review.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from llm_mitigation.config import Config, read_csv, write_csv
from .core import element_types, elements_text, located_at, structure_text


# ====================================================================== review log and status function
VOTES, VERSIONS = "review_votes.csv", "motif_versions.jsonl"
VOTE_COLS = ["kind", "item", "version", "reviewer", "role", "decision", "voted_at", "evidence",
             "risk_located_at_ids", "replaced_by", "reasons", "url", "note", "broader"]
# item ids:  motif -> "M-0001";  source -> "M-0001 aiid-12" (url in `url`);  affects -> "<risk_id> <stakeholder>"
#            leads -> "<cause risk_id> <effect risk_id>";  context -> "<Class>=<value>" (a new context value; parent in `broader`)
MOTIF, SOURCE, AFFECTS, LEADS, CONTEXT = "motif", "source", "affects", "leads", "context"
ACCEPTED, REJECTED, CONTESTED, PENDING = "accepted", "rejected", "contested", "pending"


# ------------------------------------------------------------------ storage
def votes_path(cfg: Config) -> Path:
    return Path(cfg.path("accepted_dir")) / VOTES


def read_votes(cfg: Config) -> list[dict]:
    p = votes_path(cfg)
    return [{c: r.get(c, "") or "" for c in VOTE_COLS} for r in read_csv(p)] if p.exists() else []


def _same(a: dict, b: dict) -> bool:
    return all(a[c] == b[c] for c in VOTE_COLS if c != "voted_at")


def append_votes(cfg: Config, new: list[dict]) -> int:
    """Append votes; a vote identical (except its time) to the reviewer's latest vote on that item version is
    skipped, so applying the same sheet twice changes nothing."""
    log = read_votes(cfg)
    latest: dict[tuple, dict] = {}
    for v in sorted(log, key=lambda x: x["voted_at"]):
        latest[(v["kind"], v["item"], v["version"], v["reviewer"], v["role"])] = v
    added = 0
    for v in new:
        k = (v["kind"], v["item"], v["version"], v["reviewer"], v["role"])
        if k in latest and _same(latest[k], v):
            continue
        log.append(v)
        latest[k] = v
        added += 1
    write_csv(votes_path(cfg), VOTE_COLS, sorted(log, key=lambda x: (x["voted_at"], x["kind"], x["item"], x["reviewer"])))
    return added


def motif_version(answer: dict) -> str:
    """Content hash of what a motif claims (wording excluded): risk, structure, contexts, risk location."""
    core = {"risk": answer["risk_id"],
            "elements": sorted((e["id"], "+".join([e["class"]] + sorted(element_types(e)[1:])))
                               for e in answer["elements"]),
            "flows": sorted((f["from"], f["relation"], f["to"]) for f in answer["flows"]),
            "contexts": sorted((c["class"], c["existing"], c["value"] if c["existing"] == "new" else "")
                               for c in answer["contexts"]),
            "located": sorted(located_at(answer))}
    return "v" + hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:10]


def read_versions(cfg: Config) -> dict[str, list[dict]]:
    """motif_id -> its versions in the order they were first seen."""
    p = Path(cfg.path("accepted_dir")) / VERSIONS
    out: dict[str, list[dict]] = defaultdict(list)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["motif_id"]].append(r)
    for vs in out.values():
        vs.sort(key=lambda r: r["first_seen"])
    return out


def store_versions(cfg: Config, records: list[dict]) -> int:
    """Add new motif versions (never rewrites one). The evidence of a stored version grows with new incidents."""
    cur = read_versions(cfg)
    added = 0
    for r in records:
        old = next((x for x in cur[r["motif_id"]] if x["version"] == r["version"]), None)
        if old is None:
            cur[r["motif_id"]].append(r)
            added += 1
        else:
            old["evidence"] = sorted(set(old["evidence"]) | set(r["evidence"]))
            old["support_urls"] = {**r["support_urls"], **old["support_urls"]}
    p = Path(cfg.path("accepted_dir")) / VERSIONS
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = [r for vs in cur.values() for r in vs]
    p.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n"
                         for r in sorted(rows, key=lambda x: (x["motif_id"], x["first_seen"]))), encoding="utf-8")
    return added


# ------------------------------------------------------------------ status function
def policy(cfg: Config) -> tuple[int, Fraction]:
    rc = cfg.get("review") or {}
    q = max(1, int(rc.get("min_reviewers", 1)))
    theta = Fraction(str(rc.get("threshold", "2/3"))).limit_denominator(1000)
    if not Fraction(1, 2) < theta <= 1:
        raise SystemExit(f"config review.threshold {rc.get('threshold')!r} must be above 1/2 and at most 1")
    return q, theta


@dataclass
class Status:
    status: str = PENDING
    counted: dict = field(default_factory=dict)       # reviewer -> vote that counts
    void: dict = field(default_factory=dict)          # reviewer -> reject vote made void by new evidence
    adjudicator: dict | None = None                   # the adjudicator vote that decided, if any


def status_of(votes: list[dict], version: str, evidence, q: int, theta: Fraction) -> Status:
    ev = set(evidence)
    valid = lambda v: v["decision"] == "accept" or ev <= set(v["evidence"].split())
    on_v = sorted((v for v in votes if v["version"] == version), key=lambda x: x["voted_at"])
    latest = {}
    for v in on_v:
        if v["role"] == "reviewer":
            latest[v["reviewer"]] = v
    s = Status(counted={r: v for r, v in latest.items() if valid(v)},
               void={r: v for r, v in latest.items() if not valid(v)})
    adj = [v for v in on_v if v["role"] == "adjudicator" and valid(v)]
    if adj and all(adj[-1]["voted_at"] >= v["voted_at"] for v in s.counted.values()):
        s.adjudicator, s.status = adj[-1], ACCEPTED if adj[-1]["decision"] == "accept" else REJECTED
        return s
    n = len(s.counted)
    a = sum(1 for v in s.counted.values() if v["decision"] == "accept")
    if n < q:
        s.status = PENDING
    elif Fraction(a, n) >= theta:
        s.status = ACCEPTED
    elif Fraction(n - a, n) >= theta:
        s.status = REJECTED
    else:
        s.status = CONTESTED
    return s


@dataclass
class Timeline:
    """Replay of one item over time: is it in the KG now, since when, and which version is in the KG."""
    status: Status
    version: str                 # current version
    active: bool = False
    ever_active: bool = False
    active_version: str = ""     # version whose content is (or was last) in the KG
    since: str = ""              # became active (last time)
    ended: str = ""              # stopped being active (if not active now)


def replay(votes: list[dict], versions: list[tuple[str, str, list]], q: int, theta: Fraction) -> Timeline:
    """`versions`: (version, first_seen, evidence) in order. Status is evaluated after every event."""
    events = sorted({v["voted_at"] for v in votes} | {t for _, t, _ in versions})
    cur, active, ever, active_v, since, ended, st = "", False, False, "", "", "", Status()
    for t in events:
        known = [x for x in versions if x[1] <= t]
        if not known:
            continue
        cur, _, ev = known[-1]
        st = status_of([v for v in votes if v["voted_at"] <= t], cur, ev, q, theta)
        now = st.status == ACCEPTED or (st.status == CONTESTED and active and active_v == cur)   # hysteresis
        if now and (not active or active_v != cur):
            since, ended = t, ""
        if active and not now:
            ended = t
        if now:
            active_v, ever = cur, True
        active = now
    if versions and not events:
        cur = versions[-1][0]
    return Timeline(status=st, version=cur, active=active, ever_active=ever, active_version=active_v,
                    since=since, ended=ended)


# ------------------------------------------------------------------ views used by the pipeline
def by_item(votes: list[dict]) -> dict[tuple[str, str], list[dict]]:
    out: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for v in votes:
        out[(v["kind"], v["item"])].append(v)
    return out


def motif_timelines(cfg: Config, votes: list[dict] | None = None, versions: dict | None = None) -> dict[str, Timeline]:
    q, theta = policy(cfg)
    votes = read_votes(cfg) if votes is None else votes
    versions = read_versions(cfg) if versions is None else versions
    items = by_item(votes)
    return {mid: replay(items.get((MOTIF, mid), []), [(r["version"], r["first_seen"], r["evidence"]) for r in vs], q, theta)
            for mid, vs in versions.items()}


def simple_status(cfg: Config, kind: str, item: str, evidence, votes: list[dict] | None = None) -> Status:
    """Status of a source or affects item (no versions)."""
    q, theta = policy(cfg)
    votes = read_votes(cfg) if votes is None else votes
    return status_of([v for v in votes if v["kind"] == kind and v["item"] == item], "", evidence, q, theta)


def rejection_text(st: Status) -> str:
    """For the review sheet: earlier rejections that new evidence made void."""
    if not st.void:
        return ""
    return "; ".join(f"rejected by {r} {v['voted_at'][:10]}" + (f" ({v['note']})" if v["note"] else "")
                     for r, v in sorted(st.void.items())) + " - new incidents since, so the item is open again"


def majority_location(st: Status, default: list[str]) -> list[str]:
    """Risk location of an accepted motif: the adjudicator's, else the most frequent among the accepting votes
    (each vote carries the full list; a tie keeps the LLM's)."""
    if st.adjudicator and st.adjudicator["risk_located_at_ids"].split():
        return st.adjudicator["risk_located_at_ids"].split()
    given = Counter(tuple(v["risk_located_at_ids"].split()) for v in st.counted.values() if v["decision"] == "accept"
                    and v["risk_located_at_ids"].split())
    if not given:
        return default
    top = given.most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        return default
    return list(top[0][0])


def replacement(st: Status) -> str:
    """The motif that replaces a rejected (deprecated) one: the adjudicator's, or the one all rejecting votes name."""
    if st.adjudicator:
        return st.adjudicator["replaced_by"]
    named = {v["replaced_by"] for v in st.counted.values() if v["decision"] == "reject"}
    return next(iter(named)) if len(named) == 1 else ""


def fleiss_kappa(groups: list[dict]) -> tuple[float | None, int, int]:
    """Agreement among reviewers over items decided by the largest number of reviewers. `groups`: reviewer -> decision."""
    rows = [g for g in groups if len(g) >= 2]
    if not rows:
        return None, 0, 0
    n = max(len(g) for g in rows)
    rows = [g for g in rows if len(g) == n]
    counts = [(sum(1 for d in g.values() if d == "accept"), sum(1 for d in g.values() if d == "reject")) for g in rows]
    p_i = [(a * a + r * r - n) / (n * (n - 1)) for a, r in counts]
    p_bar = sum(p_i) / len(p_i)
    p_acc = sum(a for a, _ in counts) / (len(counts) * n)
    p_e = p_acc ** 2 + (1 - p_acc) ** 2
    return (None if p_e == 1 else round((p_bar - p_e) / (1 - p_e), 3)), len(rows), n


# ====================================================================== the reviewed knowledge, derived as RDF
ACCEPTED_TTL = "accepted_motifs.ttl"   # staging/: everything the review log puts in the KG (derived; build/ maps it)
SYSTEM_NOTE = "Extracted by an LLM from an incident report; not a verified architecture."
LEDGER = "profiled_incidents.csv"
LEDGER_COLS = ["incident_id", "first_profiled"]


def now() -> str:
    return dt.datetime.now().isoformat(timespec="microseconds")   # orders votes of quick successive applies


def accepted_path(cfg: Config) -> Path:
    return Path(cfg.path("accepted_dir")) / ACCEPTED_TTL


# ------------------------------------------------------------------ incident ledger (baseline for extensions)
def read_ledger(cfg: Config) -> dict[str, str]:
    p = Path(cfg.path("accepted_dir")) / LEDGER
    return {r["incident_id"]: r["first_profiled"] for r in read_csv(p)} if p.exists() else {}


def update_ledger(cfg: Config, incident_ids) -> int:
    led = read_ledger(cfg)
    when, new = now(), [i for i in incident_ids if i not in led]
    for i in new:
        led[i] = when
    if new or not (Path(cfg.path("accepted_dir")) / LEDGER).exists():
        write_csv(Path(cfg.path("accepted_dir")) / LEDGER, LEDGER_COLS,
                  [{"incident_id": i, "first_profiled": d} for i, d in sorted(led.items())])
    return len(new)


# ------------------------------------------------------------------ what the review log puts in the KG
def reviewed_state(cfg: Config, vocab) -> dict:
    """The reviewed knowledge, computed from the review log and the motif versions (the only stored state):
    motifs that are or were in the KG, their sources, new context values, risk links and evidence systems."""
    q, theta = policy(cfg)
    log, versions = read_votes(cfg), read_versions(cfg)
    tl = motif_timelines(cfg, log, versions)
    items = by_item(log)
    risks = {r["nexus_id"]: r for r in read_csv(cfg.path("risks"))}
    active = {m for m, x in tl.items() if x.active}
    motifs, motif_values = [], {}
    for mid, x in sorted(tl.items()):
        if not x.ever_active:
            continue
        rec = next(r for r in versions[mid] if r["version"] == x.active_version)
        a = rec["answer"]
        mv = items.get((MOTIF, mid), [])
        acc_view = status_of([v for v in mv if v["decision"] == "accept"], x.active_version, rec["evidence"], q, theta)
        m = {"id": mid, "tl": x, "rec": rec, "located": majority_location(acc_view, located_at(a)),
             "replaced_by": "", "deprecation_note": ""}
        # who accepted the version in the KG: the reviewers whose vote on it counts as accept, plus the adjudicator if
        # an accept by the adjudicator decided it (for a deprecated motif: those who had accepted it)
        view = status_of(mv, x.active_version, rec["evidence"], q, theta) if x.active else acc_view
        adj = view.adjudicator if view.adjudicator and view.adjudicator["decision"] == "accept" else None
        m["reviewers"] = sorted(r for r, v in view.counted.items() if v["decision"] == "accept")
        m["adjudicator"] = adj["reviewer"] if adj else ""
        if not x.active:
            st = x.status
            repl = replacement(st) if st.status == REJECTED else ""
            m["replaced_by"] = repl if repl in active and repl != mid else ""
            why = [v["note"] for v in st.counted.values() if v["decision"] == "reject" and v["note"]]
            if st.adjudicator and st.adjudicator["note"]:
                why.append(st.adjudicator["note"])
            m["deprecation_note"] = "; ".join(why) or ("a newer version is under review" if x.version != x.active_version
                                                        else st.status)
        motifs.append(m)
        for c in a["contexts"]:
            if c["existing"] == "new":                     # a new value the motif needs (unless reviewers rejected it)
                motif_values.setdefault(vocab.context_iri(c), (c["class"], c["value"], c.get("broader", ""),
                                                               c.get("rationale", "")))
    sources, rejected_sources, links, values = defaultdict(set), defaultdict(set), [], {}
    for m in motifs:
        sources[m["id"]] |= set(m["rec"]["support_urls"].values())
    for (kind, item), vs in sorted(items.items()):
        if kind == SOURCE:
            mid, inc = item.split(" ", 1)
            st = status_of(vs, "", [inc], q, theta)
            if st.status == ACCEPTED and mid in tl and tl[mid].ever_active:
                sources[mid].add(vs[-1]["url"])
            elif st.status == REJECTED:
                rejected_sources[mid].add(inc)
        elif kind in (AFFECTS, LEADS):                     # risk ak:affects stakeholder / risk ak:leadsTo risk
            risk, other = item.split(" ", 1)
            st = status_of(vs, "", sorted({i for v in vs for i in v["evidence"].split()}), q, theta)
            obj = vocab.ns + other if kind == AFFECTS else risks.get(other, {}).get("iri")
            if st.status == ACCEPTED and risk in risks and obj:   # a risk that left the catalogues drops its links
                links.append((risks[risk]["iri"], vocab.ns + ("affects" if kind == AFFECTS else "leadsTo"), obj))
        elif kind == CONTEXT:                              # a new context value, reviewed on its own
            cls, name = item.split("=", 1)
            iri = vocab.context_iri({"class": cls, "existing": "new", "value": name})
            st = status_of(vs, "", sorted({i for v in vs for i in v["evidence"].split()}), q, theta)
            if st.status == REJECTED:
                motif_values.pop(iri, None)
            elif st.status == ACCEPTED:
                parents = [v["broader"] for v in st.counted.values() if v["decision"] == "accept" and v["broader"]]
                if st.adjudicator and st.adjudicator.get("broader"):
                    parents = [st.adjudicator["broader"]]
                parent = max(set(parents), key=parents.count) if parents else motif_values.get(iri, ("", "", "", ""))[2]
                values[iri] = (cls, name, parent, "; ".join(v["note"] for v in st.counted.values() if v["note"]))
    for iri, val in motif_values.items():
        values.setdefault(iri, val)
    return {"motifs": motifs, "sources": sources, "rejected_sources": rejected_sources, "links": links,
            "values": values, "active": active}


def to_graph(s: dict, vocab) -> "Graph":
    """The reviewed knowledge as RDF. A motif names who accepted it (ak:reviewedBy, ak:adjudicatedBy; names as text)
    in place of the LLM run that proposed it. The LLM run (model, prompt hash, date), rejecting votes, review notes
    and supporting-incident lists stay in the review log."""
    from rdflib import Graph, Literal, Namespace, URIRef
    from rdflib.namespace import DCTERMS, OWL, PROV, RDF, RDFS, SKOS, XSD
    AK, base, ns = Namespace(vocab.ns), vocab.base, vocab.ns
    g = Graph()
    for p, n in (("ak", vocab.ns), ("dct", str(DCTERMS)), ("prov", str(PROV)), ("skos", str(SKOS))):
        g.bind(p, Namespace(n))
    U, L = URIRef, lambda v, **k: Literal(v, **k)
    for m in s["motifs"]:
        mid, x, rec = m["id"], m["tl"], m["rec"]
        a = rec["answer"]
        motif, arch = U(f"{base}motif/{mid}"), U(f"{base}motif/{mid}/architecture")
        el = lambda eid: U(f"{base}motif/{mid}/{eid}")
        for t in (AK.RiskMotif, OWL.NamedIndividual):
            g.add((motif, RDF.type, t))
        g.add((motif, AK.identifier, L(mid, datatype=XSD.string)))
        g.add((motif, AK.name, L(a["name"], datatype=XSD.string)))
        g.add((motif, RDFS.label, L(a["name"], lang="en")))
        g.add((motif, AK.description, L(a["description"], datatype=XSD.string)))
        g.add((motif, AK.indicatesRisk, U(rec["risk_iri"])))
        g.add((motif, AK.requiresContext, arch))
        g.add((motif, DCTERMS.dateAccepted, L(x.since, datatype=XSD.dateTime)))
        why = ([f"Generalisation: {a['generalisation_rationale']}"] if a.get("generalisation_rationale") else []) \
            + [f"Requires {c['class']} {c['value']}: {c['rationale']}" for c in a["contexts"] if c.get("rationale")] \
            + ([f"Risk location: {a['manifests_rationale']}"] if a.get("manifests_rationale") else [])
        if why:                                            # the LLM's reasons: for readers, not facts
            g.add((motif, RDFS.comment, L(" ".join(why), lang="en")))
        if not x.active:                                   # never deleted: deprecated, possibly replaced
            g.add((motif, OWL.deprecated, L(True)))
            g.add((motif, PROV.invalidatedAtTime, L(x.ended, datatype=XSD.dateTime)))
            if m["replaced_by"]:
                g.add((motif, DCTERMS.isReplacedBy, U(f"{base}motif/{m['replaced_by']}")))
                g.add((U(f"{base}motif/{m['replaced_by']}"), DCTERMS.replaces, motif))
        for n in m["reviewers"]:                           # who accepted it (instead of the LLM run that proposed it)
            g.add((motif, AK.reviewedBy, L(n, datatype=XSD.string)))
        if m["adjudicator"]:
            g.add((motif, AK.adjudicatedBy, L(m["adjudicator"], datatype=XSD.string)))
        for t in (AK.ArchitecturalContext, OWL.NamedIndividual):
            g.add((arch, RDF.type, t))
        g.add((arch, AK.name, L(f"{a['name']}: architecture", datatype=XSD.string)))
        g.add((arch, AK.description, L(f"{structure_text(a, mark=False)}. The risk is located at "
                                       f"{elements_text(a, m['located'])}.", datatype=XSD.string)))
        for e in a["elements"]:
            g.add((arch, AK.hasElement, el(e["id"])))
            g.add((el(e["id"]), RDF.type, OWL.NamedIndividual))
            for c in element_types(e):
                g.add((el(e["id"]), RDF.type, U(ns + c)))
            if e.get("label"):
                g.add((el(e["id"]), RDFS.label, L(e["label"], lang="en")))
        for f in a["flows"]:
            g.add((el(f["from"]), U(ns + f["relation"]), el(f["to"])))
        for eid in m["located"]:
            g.add((motif, AK.manifestsAt, el(eid)))
        for c in a["contexts"]:
            g.add((motif, AK.requiresContext, U(vocab.context_iri(c))))
        for url in sorted(s["sources"][mid]):
            g.add((motif, AK.source, L(url, datatype=XSD.anyURI)))
        if x.active:                                       # evidence: the AI systems of its incidents
            for iid, sysrec in sorted((rec.get("systems") or {}).items()):
                sys_iri = U(f"{base}system/{iid}")
                g.add((motif, PROV.wasDerivedFrom, sys_iri))
                _system_triples(g, vocab, sys_iri, iid, sysrec, s["values"])
    for iri, (cls, name, parent, why) in sorted(s["values"].items()):
        v = U(iri)
        g.add((v, RDF.type, OWL.NamedIndividual))
        g.add((v, RDF.type, U(ns + cls)))
        g.add((v, AK.name, L(name, datatype=XSD.string)))
        g.add((v, AK.description, L(f"{cls} value proposed by llm-motif and accepted in review" + (f": {why}" if why else "."),
                                    datatype=XSD.string)))
        if parent:
            g.add((v, SKOS.broader, U(ns + parent)))
    for subj, pred, obj in s["links"]:
        g.add((U(subj), U(pred), U(obj)))
    return g


def _system_triples(g, vocab, sys_iri, iid: str, sysrec: dict, values: dict) -> None:
    from rdflib import Literal, Namespace, URIRef
    from rdflib.namespace import OWL, RDF, RDFS, XSD
    AK, ns = Namespace(vocab.ns), vocab.ns
    wf, arch = URIRef(f"{sys_iri}/workflow"), URIRef(f"{sys_iri}/architecture")
    a = sysrec["answer"]
    for t in (AK.AISystem, OWL.NamedIndividual):
        g.add((sys_iri, RDF.type, t))
    g.add((sys_iri, AK.name, Literal(sysrec.get("title") or f"AI system of {iid}", datatype=XSD.string)))
    g.add((sys_iri, AK.description, Literal(f"AI system described in incident {iid}. {SYSTEM_NOTE}", datatype=XSD.string)))
    g.add((sys_iri, RDFS.comment, Literal(SYSTEM_NOTE, lang="en")))
    if sysrec.get("url"):
        g.add((sys_iri, AK.source, Literal(sysrec["url"], datatype=XSD.anyURI)))
    g.add((sys_iri, AK.hasWorkflow, wf))
    for t in (AK.AIWorkflow, OWL.NamedIndividual):
        g.add((wf, RDF.type, t))
    g.add((wf, AK.isWorkflowOf, sys_iri))
    g.add((wf, AK.hasArchitecturalContext, arch))
    for t in (AK.ArchitecturalContext, OWL.NamedIndividual):
        g.add((arch, RDF.type, t))
    for e in a["elements"]:
        ei = URIRef(f"{sys_iri}/{e['id']}")
        g.add((arch, AK.hasElement, ei))
        g.add((ei, RDF.type, OWL.NamedIndividual))
        for c in element_types(e):
            g.add((ei, RDF.type, URIRef(ns + c)))
        if e.get("label"):
            g.add((ei, RDFS.label, Literal(e["label"], lang="en")))
    for f in a["flows"]:
        g.add((URIRef(f"{sys_iri}/{f['from']}"), URIRef(ns + f["relation"]), URIRef(f"{sys_iri}/{f['to']}")))
    for c in a["contexts"]:
        iri = vocab.context_iri(c)
        if c["existing"] == "new" and iri not in values:
            continue                                       # unreviewed new value: not in the KG
        prop, level = vocab.context_property(c["class"])
        g.add((sys_iri if level == "system" else wf, AK[prop], URIRef(iri)))


def derive(cfg: Config, vocab) -> dict:
    """Write the reviewed knowledge as RDF to staging/accepted_motifs.ttl (rewritten on every apply)."""
    s = reviewed_state(cfg, vocab)
    g = to_graph(s, vocab)
    path = accepted_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(g.serialize(format="turtle"), encoding="utf-8")
    systems = {iid for m in s["motifs"] if m["tl"].active for iid in (m["rec"].get("systems") or {})}
    return {"motifs_in_kg": len(s["motifs"]), "active_motifs": len(s["active"]),
            "deprecated_motifs": sum(1 for m in s["motifs"] if not m["tl"].active),
            "sources": sum(len(v) for v in s["sources"].values()), "risk_links": len(s["links"]),
            "new_context_values": len(s["values"]), "evidence_systems": len(systems), "rdf_triples": len(g)}


# ------------------------------------------------------------------ reading accepted motifs back (check, stages, export)
def load(cfg: Config, vocab, incident_by_url: dict[str, str]) -> list[dict]:
    """Motifs that are or were in the KG, in the answer format of the pipeline (from the review log, not the RDF)."""
    s = reviewed_state(cfg, vocab)
    risk_id = {r["iri"]: r["nexus_id"] for r in read_csv(cfg.path("risks"))}
    out = []
    for m in s["motifs"]:
        a, x, rec = m["rec"]["answer"], m["tl"], m["rec"]
        urls = s["sources"][m["id"]]
        out.append({"motif_key": m["id"], "accepted": True, "sources": urls, "excluded": s["rejected_sources"][m["id"]],
                    "accepted_at": x.since, "deprecated": not x.active, "version": x.active_version,
                    "replaced_by": m["replaced_by"], "answer": {
            "name": a["name"], "description": a["description"],
            "risk_id": risk_id.get(rec["risk_iri"], rec["risk_iri"]), "risk_iri": rec["risk_iri"],
            "elements": [{k: e[k] for k in ("id", "class", "label") if k in e} for e in a["elements"]],
            "flows": a["flows"],
            "contexts": [{**c, "iri": vocab.context_iri(c)} for c in a["contexts"]],
            "manifests_at": sorted(m["located"]),
            "support": sorted(incident_by_url[u] for u in urls if u in incident_by_url),
            "confidence": "", "issues": []}})
    return out
