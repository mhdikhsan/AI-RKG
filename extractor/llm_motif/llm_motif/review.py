"""Review sheets -> votes -> reviewed knowledge as RDF.

A sheet row is a vote on one item version: a motif (`new motif` / `review accepted motif`), a source incident of an
accepted motif (`add incident to accepted motif`), a risk link (`risk affects stakeholder`, `risk leads to risk`) or a
new context value. `apply` appends the votes to staging/review_votes.csv and re-derives staging/accepted_motifs.ttl
(accepted.py).
Sheets may arrive at any time, several times, in any order: the result depends only on the set of votes."""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from llm_mitigation.config import Config, read_csv, write_csv
from . import accepted as accepted_mod
from .core import Vocab, elements_text, located_at, slug, structure_text
from .stages import read_jsonl

NEW, EXTEND = "new motif", "add incident to accepted motif"
AFFECTS = "risk affects stakeholder"          # accept -> risk ak:affects stakeholder
LEADS = "risk leads to risk"                  # accept -> risk ak:leadsTo risk (cause -> effect, from incident reports)
CHANGE = "review accepted motif"              # a motif in the KG: accept = keep it, reject = deprecate it
NEWCTX = "new context value"                  # a context value the LLM proposed; linked_to = its parent (editable)
KIND = {NEW: accepted_mod.MOTIF, CHANGE: accepted_mod.MOTIF, EXTEND: accepted_mod.SOURCE, AFFECTS: accepted_mod.AFFECTS,
        LEADS: accepted_mod.LEADS, NEWCTX: accepted_mod.CONTEXT}
SHEET_COLS = ["review_item", "motif_id", "version", "context_value", "motif_level", "general_motif_id", "specific_for_context", "name",
              "description", "risk_id", "risk_name", "linked_to", "architecture", "required_contexts", "risk_appears_at",
              "risk_located_at_ids", "affected_stakeholders", "based_on_incidents", "number_of_incidents", "few_incidents",
              "quotes_found_in_text", "matches_own_incidents", "matches_other_incidents", "broader_motif_same_risk",
              "previously_rejected", "proposed_change", "replaced_by", "llm_confidence", "llm_reasons",
              "llm_notes", "reviewer", "decision", "review_note", "model", "model_version", "prompt_sha256", "run_date"]
VALID = {"accept", "reject", ""}
ADJ_COLS = ["review_item", "motif_id", "version", "context_value", "based_on_incidents", "name", "risk_id", "risk_name", "linked_to",
            "architecture", "proposed_change", "accept", "reject", "votes", "review_notes", "risk_located_at_ids",
            "replaced_by", "adjudicator", "final_decision", "adjudication_note"]
STATUS_COLS = ["review_item", "motif_id", "version", "based_on_incidents", "name", "number_of_decisions", "accept",
               "reject", "outcome", "reviewers"]
NEW_STAKEHOLDERS = "new_stakeholder_proposals.csv"   # in output/: for the team only, never mapped to the KG


def sheet_path(cfg: Config, xlsx: bool = False, reviewer: str | None = None) -> Path:
    stem = f"review_sheet_{slug(reviewer)}" if reviewer else "review_sheet"
    return Path(cfg.path("output_dir")) / (stem + (".xlsx" if xlsx else ".csv"))


def read_sheet(path: Path) -> list[dict]:
    from llm_mitigation.apply import read_sheet as _read
    return [{**r, "review_item": (r.get("review_item") or "").strip()} for r in _read(Path(path))]


def _contexts_text(a: dict) -> str:
    return "; ".join(f"{x['class']}={x['existing'] if x['existing'] != 'new' else 'NEW ' + x['value']}"
                     for x in a["contexts"]) or "none"


def _stakeholders_text(profiles: list[dict]) -> str:
    count: dict[str, int] = defaultdict(int)
    for p in profiles:
        names = {s["existing"] if s["existing"] != "new" else "NEW " + s["value"].strip()
                 for s in p["answer"].get("affected_stakeholders") or []}
        for n in names:
            count[n] += 1
    return "; ".join(f"{n} ({c})" for n, c in sorted(count.items(), key=lambda x: (-x[1], x[0]))) or "none"


def item_key(r: dict) -> tuple[str, str, str]:
    """(kind, item, version) of a sheet or adjudication row."""
    item = r["review_item"]
    if item == EXTEND:
        return accepted_mod.SOURCE, f"{r['motif_id']} {r['based_on_incidents'].strip()}", ""
    if item in (AFFECTS, LEADS):                  # risk -> stakeholder, or cause risk -> effect risk
        return KIND[item], f"{(r.get('risk_id') or '').strip()} {(r.get('linked_to') or '').strip()}", ""
    if item == NEWCTX:                            # "<Class>=<value>"; the parent (linked_to) is part of the vote
        return KIND[item], (r.get("context_value") or "").strip(), ""
    return KIND.get(item, item), r["motif_id"], (r.get("version") or "").strip()


# ====================================================================== export
def export(cfg: Config, xlsx: bool = False, force: bool = False, reviewer: str | None = None,
           vocab: Vocab | None = None, include_accepted: bool = False) -> Path:
    """Open items only: motifs that are pending, contested or reopened; accepted motifs with an unreviewed flag
    (or all accepted motifs with include_accepted); new source incidents; risk -> stakeholder pairs."""
    out = sheet_path(cfg, xlsx, reviewer)
    if out.exists() and not force:
        if any((r.get("decision") or "").strip() for r in read_sheet(out)):
            raise SystemExit(f"{out} already holds review decisions; use --force to overwrite")
    vocab = vocab or Vocab()
    q, theta = accepted_mod.policy(cfg)
    risks = {r["nexus_id"]: r for r in read_csv(cfg.path("risks"))}
    out_dir = Path(cfg.path("output_dir"))
    profiles = {p["incident_id"]: p for p in read_jsonl(out_dir / "profiles.jsonl")}
    checks = {r["motif_id"]: r for r in read_csv(out_dir / "check.csv")} if (out_dir / "check.csv").exists() else {}
    log = accepted_mod.read_votes(cfg)
    items = accepted_mod.by_item(log)
    timelines = accepted_mod.motif_timelines(cfg, log)
    rows = []
    for m in read_jsonl(out_dir / "motifs.jsonl"):
        a, key = m["answer"], m["motif_key"]
        ver = accepted_mod.motif_version(a)
        group = m.get("group_incident_ids") or a["support"]
        x = timelines.get(key)
        if x and x.active and x.active_version == ver:
            continue                                     # in the KG; reviewed again only through flags (below)
        st = accepted_mod.status_of(items.get((accepted_mod.MOTIF, key), []), ver, group, q, theta)
        if st.status in (accepted_mod.ACCEPTED, accepted_mod.REJECTED):
            continue                                     # decided; a rejection reopens only with new incidents
        sup = [s for s in a["support"] if s in profiles]
        c = checks.get(key, {})
        rows.append({
            "review_item": CHANGE if x and x.ever_active else NEW, "motif_id": key, "version": ver,
            "motif_level": m.get("level", "general"), "general_motif_id": m.get("parent_key", ""),
            "specific_for_context": m.get("context", ""), "name": a["name"], "description": a["description"],
            "risk_id": a["risk_id"], "risk_name": risks.get(a["risk_id"], {}).get("name", ""),
            "architecture": structure_text(a), "required_contexts": _contexts_text(a),
            "risk_appears_at": elements_text(a, located_at(a)),
            "risk_located_at_ids": " ".join(located_at(a)),     # editable: the reviewer may correct it
            "affected_stakeholders": _stakeholders_text([profiles[s] for s in sup]),
            "based_on_incidents": " ".join(sup), "number_of_incidents": len(sup),
            "few_incidents": "yes" if len(sup) < cfg["group"]["min_support_flag"] else "",
            "quotes_found_in_text": f"{sum(profiles[s]['evidence_found'] for s in sup)} of "
                                    f"{sum(profiles[s]['evidence_total'] for s in sup)}",
            "matches_own_incidents": c.get("matches_own_incidents", ""),
            "matches_other_incidents": c.get("matches_other_incidents", ""),
            "broader_motif_same_risk": c.get("broader_motif_same_risk", ""),
            "previously_rejected": accepted_mod.rejection_text(st),
            "proposed_change": "contested: " + _votes_text(st) if st.status == accepted_mod.CONTESTED else "",
            "llm_confidence": a["confidence"], "llm_reasons": _motif_reasons(a), "llm_notes": " | ".join(a["issues"]),
            "model": m["model"],
            "model_version": m["model_version"], "prompt_sha256": m["prompt_sha256"], "run_date": m["run_date"],
            "reviewer": reviewer or "", "decision": "", "review_note": ""})
    rows.sort(key=lambda r: (r["general_motif_id"] or r["motif_id"], r["motif_level"] != "general",
                             r["specific_for_context"], r["motif_id"]))
    rows += _change_rows(cfg, risks, timelines, items, reviewer, include_accepted)
    rows += _extension_rows(cfg, vocab, profiles, risks, log, reviewer)
    rows += _affects_rows(cfg, vocab, profiles, risks, log, reviewer)
    rows += _leads_rows(cfg, profiles, risks, log, reviewer)
    rows += _new_context_rows(cfg, vocab, profiles, read_jsonl(out_dir / "motifs.jsonl"), log, reviewer)
    rows = [{c: r.get(c, "") for c in SHEET_COLS} for r in rows]
    if xlsx:
        from openpyxl import Workbook
        from openpyxl.worksheet.datavalidation import DataValidation
        wb = Workbook()
        ws = wb.active
        ws.append(SHEET_COLS)
        for r in rows:
            ws.append([r[c] for c in SHEET_COLS])
        dv = DataValidation(type="list", formula1='"accept,reject"', allow_blank=True)
        ws.add_data_validation(dv)
        col = chr(ord("A") + SHEET_COLS.index("decision"))
        dv.add(f"{col}2:{col}{len(rows) + 1}")
        out.parent.mkdir(parents=True, exist_ok=True)
        wb.save(out)
    else:
        write_csv(out, SHEET_COLS, rows)
    return out


def _motif_reasons(a: dict) -> str:
    """The LLM's reasons for a motif, for the reviewer."""
    why = [f"generalisation: {a['generalisation_rationale']}"] if a.get("generalisation_rationale") else []
    why += [f"{c['class']}={c['existing'] if c['existing'] != 'new' else 'NEW ' + c['value']}: {c['rationale']}"
            for c in a["contexts"] if c.get("rationale")]
    why += [f"risk location: {a['manifests_rationale']}"] if a.get("manifests_rationale") else []
    return " | ".join(why)


def _new_context_rows(cfg: Config, vocab: Vocab, profiles: dict, motifs: list[dict], log: list[dict],
                      reviewer: str | None) -> list[dict]:
    """Context values the LLM proposed (`existing: new`), each with a parent from the controlled vocabulary.
    Offered when at least `new_context.min_support` incidents propose it or a candidate motif requires it.
    accept = the value enters the KG under the parent in linked_to (reviewers may correct the parent)."""
    min_support = int((cfg.get("new_context") or {}).get("min_support", 2))
    found: dict[str, dict] = {}
    def note(c, iid=None, motif=None):
        key = f"{c['class']}={c['value'].strip()}"
        slot = found.setdefault(vocab.context_iri(c), {"key": key, "cls": c["class"], "parents": [], "why": [],
                                                       "incidents": set(), "motifs": set()})
        if c.get("broader"):
            slot["parents"].append(c["broader"])
        if c.get("rationale"):
            slot["why"].append(c["rationale"])
        if iid:
            slot["incidents"].add(iid)
        if motif:
            slot["motifs"].add(motif)
    for iid, p in profiles.items():
        for c in p["answer"]["contexts"]:
            if c["existing"] == "new":
                note(c, iid=iid)
    for m in motifs:
        for c in m["answer"]["contexts"]:
            if c["existing"] == "new":
                note(c, motif=m["motif_key"])
    rows = []
    for iri, s in sorted(found.items(), key=lambda x: x[1]["key"]):
        if len(s["incidents"]) < min_support and not s["motifs"]:
            continue
        ids = sorted(s["incidents"])
        st = accepted_mod.simple_status(cfg, accepted_mod.CONTEXT, s["key"], ids, log)
        if st.status in (accepted_mod.ACCEPTED, accepted_mod.REJECTED):
            continue
        parent = max(set(s["parents"]), key=s["parents"].count) if s["parents"] else ""
        rows.append({
            "review_item": NEWCTX, "context_value": s["key"], "name": s["key"].split("=", 1)[1], "linked_to": parent,
            "description": f"New {s['cls']} value proposed by the LLM, as a kind of {parent or '(no parent given)'}"
                           + (f"; required by candidate motifs {' '.join(sorted(s['motifs']))}" if s["motifs"] else "")
                           + ". Accept to add it to the vocabulary under the value in linked_to (correct it if needed).",
            "based_on_incidents": " ".join(ids), "number_of_incidents": len(ids),
            "previously_rejected": accepted_mod.rejection_text(st), "llm_reasons": " | ".join(dict.fromkeys(s["why"]))[:1000],
            "reviewer": reviewer or "", "decision": "", "review_note": ""})
    return rows


def _votes_text(st: accepted_mod.Status) -> str:
    return "; ".join(f"{r}={v['decision']}" for r, v in sorted(st.counted.items()))


def _change_rows(cfg: Config, risks: dict, timelines: dict, items: dict, reviewer: str | None,
                 include_accepted: bool) -> list[dict]:
    """Motifs in the KG to look at again: automatic flags from `check` that no vote on that version has addressed,
    a contested state (kept active by hysteresis), or every accepted motif with include_accepted.
    accept = keep it; reject = deprecate it (replaced by the motif in replaced_by, if filled)."""
    out_dir = Path(cfg.path("output_dir"))
    flags: dict[str, list[dict]] = defaultdict(list)
    path = out_dir / "accepted_motif_flags.csv"
    for f in read_csv(path) if path.exists() else []:
        flags[f["motif_id"]].append(f)
    versions = accepted_mod.read_versions(cfg)
    rows = []
    for mid, x in sorted(timelines.items()):
        if not x.ever_active:
            continue
        if not x.active:                                  # deprecated: only on request (a reviewer may change their mind)
            if not include_accepted or x.version != x.active_version:
                continue
            reasons, todo = ["deprecated"], []
        else:
            mv = [v for v in items.get((accepted_mod.MOTIF, mid), []) if v["version"] == x.active_version]
            seen = {r.strip() for v in mv for r in v["reasons"].split(";")}
            todo = [f for f in flags.get(mid, []) if f["reason"] not in seen]
            reasons = [f["reason"] for f in todo]
            if x.status.status == accepted_mod.CONTESTED:
                reasons.append("contested")
            if include_accepted and not reasons:
                reasons.append("requested")
        if not reasons:
            continue
        rec = next(r for r in versions[mid] if r["version"] == x.active_version)
        a = rec["answer"]
        repl = next((f["suggested_replaced_by"] for f in todo if f["suggested_replaced_by"]), "")
        detail = [f"{f['reason']}: {f['detail']}" for f in todo]
        if x.status.status == accepted_mod.CONTESTED:
            detail.append("contested: " + _votes_text(x.status))
        state = "This motif is in the KG. " if x.active else "This motif is deprecated in the KG. "
        rows.append({
            "review_item": CHANGE, "motif_id": mid, "version": x.active_version, "name": a["name"],
            "description": state + (" | ".join(detail) + ". " if detail else "") +
                           "accept = keep (or reinstate) it; reject = deprecate it (replaced by the motif in replaced_by, if filled).",
            "risk_id": a["risk_id"], "risk_name": risks.get(a["risk_id"], {}).get("name", ""),
            "architecture": structure_text(a), "required_contexts": _contexts_text(a),
            "risk_appears_at": elements_text(a, located_at(a)), "risk_located_at_ids": " ".join(located_at(a)),
            "based_on_incidents": " ".join(rec["evidence"]), "number_of_incidents": len(rec["evidence"]),
            "proposed_change": "; ".join(reasons), "replaced_by": repl,
            "reviewer": reviewer or "", "decision": "", "review_note": ""})
    return rows


def _extension_rows(cfg: Config, vocab: Vocab, profiles: dict, risks: dict, log: list[dict],
                    reviewer: str | None) -> list[dict]:
    path = Path(cfg.path("output_dir")) / "extensions.csv"
    ext = read_csv(path) if path.exists() else []
    if not ext:
        return []
    acc = {m["motif_key"]: m for m in accepted_mod.load(cfg, vocab, {}) if not m["deprecated"]}
    rows = []
    for e in sorted(ext, key=lambda x: (x["motif_id"], x["incident_id"])):
        m, p = acc.get(e["motif_id"]), profiles.get(e["incident_id"])
        if not m or not p:                              # stale file (motif or profile gone)
            continue
        item = f"{e['motif_id']} {e['incident_id']}"
        if accepted_mod.simple_status(cfg, accepted_mod.SOURCE, item, [e["incident_id"]], log).status in (accepted_mod.ACCEPTED, accepted_mod.REJECTED):
            continue
        a = m["answer"]
        rows.append({
            "review_item": EXTEND, "motif_id": e["motif_id"], "name": a["name"],
            "description": f"New incident {e['incident_id']}: {e['incident_title']} ({e['incident_url']}). "
                           f"Accept to add it as a source of this accepted motif.",
            "risk_id": a["risk_id"], "risk_name": risks.get(a["risk_id"], {}).get("name", ""),
            "architecture": structure_text(a), "required_contexts": _contexts_text(a),
            "risk_appears_at": elements_text(a, located_at(a)), "risk_located_at_ids": " ".join(located_at(a)),
            "affected_stakeholders": _stakeholders_text([p]),
            "based_on_incidents": e["incident_id"], "number_of_incidents": 1,
            "quotes_found_in_text": f"{p['evidence_found']} of {p['evidence_total']}", "matches_own_incidents": "1 of 1",
            "llm_confidence": p["answer"].get("confidence", ""),
            "llm_notes": " | ".join(p["answer"].get("issues") or []), "model": p.get("model", ""),
            "model_version": p.get("model_version", ""), "prompt_sha256": p.get("prompt_sha256", ""),
            "run_date": p.get("run_date", ""), "reviewer": reviewer or "", "decision": "", "review_note": ""})
    return rows


def _affects_rows(cfg: Config, vocab: Vocab, profiles: dict, risks: dict, log: list[dict],
                  reviewer: str | None) -> list[dict]:
    """Risk -> stakeholder pairs: the top risk of an incident and an existing Stakeholder it names as affected,
    offered when at least `affects.min_support` incidents support the pair. Proposed new stakeholders are only
    listed in output/new_stakeholder_proposals.csv for the team (they may contain personal names)."""
    from .stages import top_risk
    labels = dict(vocab.stakeholders)
    min_support = int((cfg.get("affects") or {}).get("min_support", 2))
    pairs: dict[tuple[str, str], list] = defaultdict(list)
    proposals: dict[str, list] = defaultdict(list)
    for iid, p in sorted(profiles.items()):
        risk = top_risk(p["answer"])
        for s in p["answer"].get("affected_stakeholders") or []:
            if s["existing"] == "new":
                proposals[s["value"].strip()].append(iid)
            elif s["existing"] in labels and risk in risks:
                pairs[(risk, s["existing"])].append((iid, (s.get("evidence") or "").strip()))
    write_csv(Path(cfg.path("output_dir")) / NEW_STAKEHOLDERS, ["proposed_stakeholder", "number_of_incidents", "incidents"],
              [{"proposed_stakeholder": v, "number_of_incidents": len(ids), "incidents": " ".join(sorted(set(ids)))}
               for v, ids in sorted(proposals.items(), key=lambda x: (-len(x[1]), x[0].lower()))])
    rows = []
    for (risk, sh), hits in sorted(pairs.items()):
        ids = sorted({i for i, _ in hits})
        if len(ids) < min_support:
            continue
        st = accepted_mod.simple_status(cfg, accepted_mod.AFFECTS, f"{risk} {sh}", ids, log)
        if st.status in (accepted_mod.ACCEPTED, accepted_mod.REJECTED):
            continue                                      # decided; a rejection reopens only with new incidents
        quotes = [f"{i}: \"{q}\"" for i, q in hits if q][:5]
        rows.append({
            "review_item": AFFECTS, "risk_id": risk, "risk_name": risks[risk].get("name", ""), "linked_to": sh,
            "name": f"{risks[risk].get('name', risk)} affects {labels[sh] or sh}",
            "description": f"{len(ids)} incidents whose top risk is {risk} name {labels[sh] or sh} as affected. "
                           f"Accept to add: risk ak:affects stakeholder.",
            "based_on_incidents": " ".join(ids), "number_of_incidents": len(ids),
            "few_incidents": "yes" if len(ids) < cfg["group"]["min_support_flag"] else "",
            "previously_rejected": accepted_mod.rejection_text(st), "llm_notes": " | ".join(quotes),
            "reviewer": reviewer or "", "decision": "", "review_note": ""})
    return rows


def _leads_rows(cfg: Config, profiles: dict, risks: dict, log: list[dict], reviewer: str | None) -> list[dict]:
    """Cause -> effect pairs of risks that incident reports state (profile `risk_chain`), offered when at least
    `leads_to.min_support` incidents support the same pair."""
    min_support = int((cfg.get("leads_to") or {}).get("min_support", 2))
    pairs: dict[tuple[str, str], list] = defaultdict(list)
    for iid, p in sorted(profiles.items()):
        for c in p["answer"].get("risk_chain") or []:
            if c["cause"] in risks and c["effect"] in risks and c["cause"] != c["effect"]:
                pairs[(c["cause"], c["effect"])].append((iid, (c.get("evidence") or "").strip()))
    rows = []
    for (cause, effect), hits in sorted(pairs.items()):
        ids = sorted({i for i, _ in hits})
        if len(ids) < min_support:
            continue
        st = accepted_mod.simple_status(cfg, accepted_mod.LEADS, f"{cause} {effect}", ids, log)
        if st.status in (accepted_mod.ACCEPTED, accepted_mod.REJECTED):
            continue                                      # decided; a rejection reopens only with new incidents
        name = lambda r: risks[r].get("name", r)
        rows.append({
            "review_item": LEADS, "risk_id": cause, "risk_name": name(cause), "linked_to": effect,
            "name": f"{name(cause)} leads to {name(effect)}",
            "description": f"{len(ids)} incident reports state that {cause} led to {effect}. "
                           f"Accept to add: risk ak:leadsTo risk.",
            "based_on_incidents": " ".join(ids), "number_of_incidents": len(ids),
            "few_incidents": "yes" if len(ids) < cfg["group"]["min_support_flag"] else "",
            "previously_rejected": accepted_mod.rejection_text(st),
            "llm_notes": " | ".join([f"{i}: \"{q}\"" for i, q in hits if q][:5]),
            "reviewer": reviewer or "", "decision": "", "review_note": ""})
    return rows


# ====================================================================== sheets -> votes
def collect(paths: list[Path]) -> tuple[dict[tuple, dict], list[str]]:
    """Rows with a decision, per (kind, item, version): row, votes, notes, locations, replacements, reasons."""
    items, errors = {}, []
    for path in paths:
        for i, r in enumerate(read_sheet(Path(path)), start=2):
            where = f"{Path(path).name} row {i}"
            d = (r.get("decision") or "").strip().lower()
            who = (r.get("reviewer") or "").strip()
            if d not in VALID:
                errors.append(f"{where}: decision {r.get('decision')!r} is not accept/reject/empty")
                continue
            if r["review_item"] not in KIND:
                errors.append(f"{where}: unknown review_item {r['review_item']!r}")
                continue
            it = items.setdefault(item_key(r), {"row": r, "votes": {}, "notes": {}, "locations": {}, "replaced_by": {},
                                                "reasons": {}, "broader": {}})
            if not d:
                continue
            if not who:
                errors.append(f"{where}: {d} without a reviewer")
                continue
            if who in it["votes"] and it["votes"][who] != d:
                errors.append(f"{where}: {who} decided this row differently in another sheet of this apply")
                continue
            it["votes"][who] = d
            it["notes"][who] = (r.get("review_note") or "").strip()
            it["locations"][who] = " ".join((r.get("risk_located_at_ids") or "").replace(",", " ").split())
            it["replaced_by"][who] = (r.get("replaced_by") or "").strip()
            it["reasons"][who] = (r.get("proposed_change") or "").strip()
            if r["review_item"] == NEWCTX:                # the parent the reviewer accepts (may correct the LLM's)
                it["broader"][who] = (r.get("linked_to") or "").strip()
    return items, errors


def _vote(key: tuple, row: dict, who: str, role: str, d: str, stamp: str, note: str, location: str,
          replaced_by: str, reasons: str, url: str, broader: str = "") -> dict:
    return {"kind": key[0], "item": key[1], "version": key[2], "reviewer": who, "role": role, "decision": d,
            "voted_at": stamp, "evidence": " ".join(sorted(row["based_on_incidents"].split())),
            "risk_located_at_ids": location if d == "accept" else "", "replaced_by": replaced_by if d == "reject" else "",
            "reasons": reasons, "url": url, "note": note, "broader": broader if d == "accept" else ""}


def _system_snapshot(p: dict) -> dict:
    """An incident profile as evidence of a motif: the AI system and workflow, without quotes from the incident
    text (CC BY-SA; staging/ is committed). Title and URL identify the incident."""
    a = p["answer"]
    strip = lambda items: [{k: v for k, v in x.items() if k != "evidence"} for x in items or []]
    return {"title": p.get("title", ""), "url": p.get("url", ""), "answer": {
        "elements": strip(a["elements"]), "flows": a["flows"], "contexts": a["contexts"],
        "affected_stakeholders": strip(a.get("affected_stakeholders")), "failure_point": a.get("failure_point", ""),
        "risks": a.get("risks", [])}}


def read_adjudication(path: Path) -> tuple[list[dict], list[str]]:
    """Adjudicated rows (final_decision accept/reject with an adjudicator); empty rows are ignored."""
    if not Path(path).exists():
        return [], []
    out, errors = [], []
    for i, r in enumerate(read_sheet(Path(path)), start=2):
        d = (r.get("final_decision") or "").strip().lower()
        if not d:
            continue
        if d not in ("accept", "reject"):
            errors.append(f"{Path(path).name} row {i}: final_decision {r['final_decision']!r} is not accept/reject")
        elif not (r.get("adjudicator") or "").strip():
            errors.append(f"{Path(path).name} row {i}: final_decision without an adjudicator")
        else:
            out.append({**r, "final_decision": d, "adjudicator": r["adjudicator"].strip()})
    return out, errors


def build_votes(cfg: Config, vocab: Vocab, paths: list[Path], adjudication: Path | None) -> tuple[list[dict], list[dict], dict, list[str]]:
    """Sheets (+ adjudication) -> (votes, motif versions to store, items, errors). Nothing is written."""
    out_dir = Path(cfg.path("output_dir"))
    motifs = {}
    for m in read_jsonl(out_dir / "motifs.jsonl"):
        motifs[(m["motif_key"], accepted_mod.motif_version(m["answer"]))] = m
    stored = accepted_mod.read_versions(cfg)
    known = {(mid, r["version"]): r for mid, vs in stored.items() for r in vs}
    profiles = {p["incident_id"]: p for p in read_jsonl(out_dir / "profiles.jsonl")}
    risks = {r["nexus_id"]: r for r in read_csv(cfg.path("risks"))}
    stakeholders = {i for i, _ in vocab.stakeholders}
    motif_ids = {k[0] for k in motifs} | set(stored)
    stamp = accepted_mod.now()
    items, errors = collect(paths)
    adj_rows, adj_errors = read_adjudication(Path(adjudication) if adjudication else adjudication_path(cfg))
    errors += adj_errors
    out, versions = [], {}

    def answer_of(mid, ver):
        if (mid, ver) in known:
            return known[(mid, ver)]["answer"]
        return motifs[(mid, ver)]["answer"] if (mid, ver) in motifs else None

    def check(key, row, decisions, adjudicator=False, it_broader=None):   # decisions: [(who, d, location, replaced_by)]
        it_broader = it_broader or {}
        kind, item, ver = key
        if kind == accepted_mod.MOTIF:
            a = answer_of(item, ver)
            if a is None:
                return [f"motif {item} version {ver or '?'}: not in output/motifs.jsonl nor reviewed before"]
            if (item, ver) not in known and (item, ver) not in versions:
                m = motifs[(item, ver)]
                if a["risk_id"] not in risks:
                    return [f"motif {item}: risk {a['risk_id']!r} not in staging/risks.csv"]
                group = m.get("group_incident_ids") or a["support"]
                versions[(item, ver)] = {
                    "motif_id": item, "version": ver, "first_seen": stamp, "answer": a, "evidence": sorted(group),
                    "support_urls": {s: profiles[s]["url"] for s in a["support"] if s in profiles and profiles[s].get("url")},
                    "risk_iri": risks[a["risk_id"]]["iri"], "level": m.get("level", "general"),
                    "parent_key": m.get("parent_key", ""), "context": m.get("context", ""), "model": m.get("model", ""),
                    "model_version": m.get("model_version", ""), "prompt_sha256": m.get("prompt_sha256", ""),
                    "run_date": m.get("run_date", ""),
                    "systems": {s: _system_snapshot(profiles[s]) for s in a["support"] if s in profiles}}
            ids = {e["id"] for e in a["elements"]}
            errs = []
            for who, d, loc, repl in decisions:
                bad = [x for x in loc.split() if x not in ids]
                if d == "accept" and (bad or (not loc.split() and not adjudicator)):
                    errs.append(f"motif {item}: {who}'s risk_located_at_ids {loc!r} must be element ids of the motif "
                                f"({' '.join(sorted(ids))})")
                if d == "reject" and repl and (repl == item or repl not in motif_ids):
                    errs.append(f"motif {item}: {who}'s replaced_by {repl!r} is not another motif")
            return errs
        if kind == accepted_mod.SOURCE:
            mid, inc = item.split(" ", 1)
            if mid not in motif_ids:
                return [f"add incident {inc} to {mid}: unknown motif"]
            if inc not in profiles or not profiles[inc].get("url"):
                return [f"add incident {inc} to {mid}: incident has no profile with a URL"]
            return []
        if kind == accepted_mod.CONTEXT:
            cls, value = item.split("=", 1) if "=" in item else ("", item)
            if cls not in vocab.context_classes or not value:
                return [f"new context value {item!r}: expected <Class>=<value> with an application context class"]
            valid = {i for i, _ in vocab.existing.get(cls, [])}
            parents = {it_broader.get(w, "") for w, d, *_ in decisions if d == "accept"} if not adjudicator \
                else {row.get("linked_to", "").strip()}
            bad = sorted(p for p in parents if p not in valid)
            return [f"new context value {item!r}: parent {p!r} (linked_to) is not an existing {cls} value" for p in bad]
        risk, other = item.split(" ", 1)
        what = "affects" if kind == accepted_mod.AFFECTS else "leads to"
        if risk not in risks:
            return [f"{risk} {what} {other}: risk not in staging/risks.csv"]
        if kind == accepted_mod.AFFECTS and other not in stakeholders:
            return [f"{risk} affects {other}: {other!r} is not an existing Stakeholder"]
        if kind == accepted_mod.LEADS and (other not in risks or other == risk):
            return [f"{risk} leads to {other}: the effect must be another risk in staging/risks.csv"]
        return []

    url_of = lambda key: profiles.get(key[1].split(" ", 1)[1], {}).get("url", "") if key[0] == accepted_mod.SOURCE else ""

    def seen(key, v):
        """A motif vote saw the motif version's evidence (its whole group), so a later reject is void only when the
        group gains incidents; other items carry the incidents of their row."""
        rec = versions.get((key[1], key[2])) or known.get((key[1], key[2])) if key[0] == accepted_mod.MOTIF else None
        if rec:
            v["evidence"] = " ".join(sorted(rec["evidence"]))
        return v

    for key, it in sorted(items.items()):
        if not it["votes"]:
            continue
        decisions = [(w, d, it["locations"][w], it["replaced_by"][w]) for w, d in it["votes"].items()]
        errs = check(key, it["row"], decisions, it_broader=it["broader"])
        errors += errs
        if errs:
            continue
        for w, d in sorted(it["votes"].items()):
            out.append(seen(key, _vote(key, it["row"], w, "reviewer", d, stamp, it["notes"][w], it["locations"][w],
                                       it["replaced_by"][w], it["reasons"][w], url_of(key), it["broader"].get(w, ""))))
    for r in adj_rows:
        key = item_key(r)
        loc = " ".join((r.get("risk_located_at_ids") or "").replace(",", " ").split())
        repl = (r.get("replaced_by") or "").strip()
        errs = check(key, r, [(r["adjudicator"], r["final_decision"], loc, repl)], adjudicator=True)
        errors += errs
        if not errs:
            out.append(seen(key, _vote(key, r, r["adjudicator"], "adjudicator", r["final_decision"], stamp,
                                       (r.get("adjudication_note") or "").strip(), loc, repl, r.get("proposed_change", ""),
                                       url_of(key), (r.get("linked_to") or "").strip() if key[0] == accepted_mod.CONTEXT else "")))
    return out, list(versions.values()), items, errors


# ====================================================================== status (dry run) and apply
def adjudication_path(cfg: Config) -> Path:
    return Path(cfg.path("output_dir")) / "adjudication.csv"


def _outcomes(cfg: Config, log: list[dict], versions: dict, items: dict) -> dict[tuple, accepted_mod.Status]:
    q, theta = accepted_mod.policy(cfg)
    by = accepted_mod.by_item(log)
    timelines = accepted_mod.motif_timelines(cfg, log, versions)
    out = {}
    for key, it in items.items():
        kind, item, ver = key
        if kind == accepted_mod.MOTIF:
            evidence = it["row"]["based_on_incidents"].split()
            x = timelines.get(item)
            ev = next((r["evidence"] for r in versions.get(item, []) if r["version"] == ver), evidence)
            out[key] = accepted_mod.status_of(by.get((kind, item), []), ver, ev, q, theta)
            if x and x.active and x.active_version == ver and out[key].status == accepted_mod.CONTESTED:
                out[key].status = "accepted (contested)"          # hysteresis: stays in the KG, flagged
        else:
            ev = sorted({i for v in by.get((kind, item), []) for i in v["evidence"].split()})
            out[key] = accepted_mod.status_of(by.get((kind, item), []), "", ev, q, theta)
    return out


def write_adjudication(cfg: Config, items: dict, outcomes: dict, keep_filled: bool = False) -> int:
    """output/adjudication.csv: the items of these sheets that are contested, with all counted votes and notes.
    keep_filled (review-status): rows whose decision is filled but not applied yet stay in the file."""
    path = adjudication_path(cfg)
    keep = ("adjudicator", "final_decision", "adjudication_note", "risk_located_at_ids", "replaced_by")
    old = {item_key(r): r for r in read_sheet(path)} if path.exists() else {}      # filled decisions survive a rewrite
    rows = []
    for key, it in sorted(items.items()):
        st = outcomes.get(key)
        filled = keep_filled and (old.get(key, {}).get("final_decision") or "").strip()
        if not st or ("contested" not in st.status and not filled):
            continue
        r, v = it["row"], st.counted
        acc = [w for w, x in v.items() if x["decision"] == "accept"]
        rows.append({"review_item": r["review_item"], "motif_id": r.get("motif_id", ""), "version": key[2],
                     "context_value": r.get("context_value", ""),
                     "based_on_incidents": r["based_on_incidents"], "name": r.get("name", ""),
                     "risk_id": r.get("risk_id", ""), "risk_name": r.get("risk_name", ""),
                     "linked_to": r.get("linked_to", ""), "architecture": r.get("architecture", ""),
                     "proposed_change": r.get("proposed_change", ""), "accept": len(acc), "reject": len(v) - len(acc),
                     "votes": "; ".join(f"{w}={x['decision']}" for w, x in sorted(v.items())),
                     "review_notes": " | ".join(f"{w}: {x['note']}" for w, x in sorted(v.items()) if x["note"]),
                     "risk_located_at_ids": "", "replaced_by": "", "adjudicator": "", "final_decision": "",
                     "adjudication_note": ""})
        prev = old.get(key)
        if prev:
            rows[-1].update({c: prev.get(c, "") for c in keep if (prev.get(c) or "").strip()})
    if rows or path.exists():
        write_csv(path, ADJ_COLS, rows)
    return len(rows)


def _merged_versions(cfg: Config, new: list[dict]) -> dict:
    cur = accepted_mod.read_versions(cfg)
    for r in new:
        if not any(x["version"] == r["version"] for x in cur[r["motif_id"]]):
            cur[r["motif_id"]].append(r)
    return cur


def status(cfg: Config, paths: list[Path], vocab: Vocab | None = None) -> dict:
    """Dry run: the outcome of each row if these sheets were applied now. Writes review_status.csv and
    adjudication.csv (output/), never staging/."""
    vocab = vocab or Vocab()
    new, versions, items, errors = build_votes(cfg, vocab, paths, None)
    log = accepted_mod.read_votes(cfg) + new
    outcomes = _outcomes(cfg, log, _merged_versions(cfg, versions), items)
    rows = []
    for key, it in sorted(items.items()):
        st = outcomes.get(key, accepted_mod.Status())
        v = st.counted
        rows.append({"review_item": it["row"]["review_item"], "motif_id": key[1], "version": key[2],
                     "based_on_incidents": it["row"]["based_on_incidents"], "name": it["row"].get("name", ""),
                     "number_of_decisions": len(v), "accept": sum(1 for x in v.values() if x["decision"] == "accept"),
                     "reject": sum(1 for x in v.values() if x["decision"] == "reject"), "outcome": st.status,
                     "reviewers": "; ".join(f"{w}={x['decision']}" for w, x in sorted(v.items()))})
    path = Path(cfg.path("output_dir")) / "review_status.csv"
    write_csv(path, STATUS_COLS, rows)
    conflicts = write_adjudication(cfg, items, outcomes, keep_filled=True)
    kappa, k_rows, k_raters = accepted_mod.fleiss_kappa([{w: x["decision"] for w, x in st.counted.items()} for st in outcomes.values()])
    q, theta = accepted_mod.policy(cfg)
    no_note = sum(1 for st in outcomes.values() for x in st.counted.values() if x["decision"] == "reject" and not x["note"])
    count = lambda s: sum(1 for r in rows if r["outcome"] == s)
    return {"file": str(path), "min_reviewers": q, "threshold": str(theta), "rows": len(rows),
            "accept": count(accepted_mod.ACCEPTED), "reject": count(accepted_mod.REJECTED), "contested": count(accepted_mod.CONTESTED),
            "accepted_but_contested": count("accepted (contested)"), "pending": count(accepted_mod.PENDING),
            "adjudication_file": str(adjudication_path(cfg)) if conflicts else "",
            "fleiss_kappa": kappa, "kappa_rows": k_rows, "kappa_reviewers_per_row": k_raters,
            "rejects_without_note": no_note, "sheet_errors": errors}


def apply(cfg: Config, review: Path | list[Path], vocab: Vocab | None = None, adjudication: Path | None = None) -> dict:
    """Append the votes of the sheets (and of the adjudication file) to staging/review_votes.csv, store the reviewed
    motif versions, and re-derive every accepted_* table. Errors in any sheet: nothing is written."""
    paths = [Path(p) for p in (review if isinstance(review, (list, tuple)) else [review])]
    vocab = vocab or Vocab()
    before = accepted_mod.motif_timelines(cfg)
    new, versions, items, errors = build_votes(cfg, vocab, paths, adjudication)
    if errors:
        raise SystemExit("apply: review sheets have errors, nothing written:\n  " + "\n  ".join(errors))
    accepted_mod.store_versions(cfg, versions)
    added = accepted_mod.append_votes(cfg, new)
    derived = accepted_mod.derive(cfg, vocab)
    log = accepted_mod.read_votes(cfg)
    after = accepted_mod.motif_timelines(cfg, log)
    outcomes = _outcomes(cfg, log, accepted_mod.read_versions(cfg), items)
    waiting = write_adjudication(cfg, items, outcomes)
    count = lambda s: sum(1 for st in outcomes.values() if st.status == s)
    q, theta = accepted_mod.policy(cfg)
    return {"sheets": len(paths), "min_reviewers": q, "threshold": str(theta), "votes_added": added,
            "rows_decided": sum(1 for it in items.values() if it["votes"]),
            "accepted": count(accepted_mod.ACCEPTED), "rejected": count(accepted_mod.REJECTED), "contested": count(accepted_mod.CONTESTED),
            "accepted_but_contested": count("accepted (contested)"), "pending": count(accepted_mod.PENDING),
            "decided_by_adjudication": sum(1 for st in outcomes.values() if st.adjudicator),
            "adjudication_waiting": waiting,
            "newly_accepted": sorted(m for m, x in after.items() if x.active and not (before.get(m) and before[m].active)),
            "newly_deprecated": sorted(m for m, x in after.items() if not x.active and x.ever_active
                                       and before.get(m) and before[m].active),
            **derived}
