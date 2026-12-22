from __future__ import annotations
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from llm_mitigation.config import Config, read_csv, write_csv

from . import accepted as accepted_mod
from .core import Vocab, out_file

MOTIF_COLS = ["motif_id", "risk_id", "mit_subdomains", "mit_domains", "detections", "correct_strict",
              "correct_lenient", "precision_strict", "precision_lenient"]
DETECTION_COLS = ["incident_id", "subset", "motif_id", "risk_id", "mit_labels", "correct_strict", "correct_lenient"]


def eval_cfg(cfg: Config) -> dict:
    return {"test_fraction": 0.0, "seed": "airkg", "strict_predicates": ["exactMatch", "closeMatch"],
            "lenient_predicates": ["broadMatch"], **(cfg.get("evaluation") or {})}


def labelled(inc: dict) -> bool:
    return inc.get("source") == "aiid" and bool(inc.get("mit_risk_ids", "").strip())


def is_test(cfg: Config, inc: dict) -> bool:
    e = eval_cfg(cfg)
    frac = float(e["test_fraction"])
    if frac <= 0 or not labelled(inc):
        return False
    h = int(hashlib.sha256(f"{e['seed']}|{inc['incident_id']}".encode("utf-8")).hexdigest()[:8], 16)
    return h % 10000 < round(frac * 10000)


def test_ids(cfg: Config) -> set[str]:
    path = cfg.path("incidents")
    return {r["incident_id"] for r in read_csv(path) if is_test(cfg, r)} if path.is_file() else set()


def mit_domains(risks: dict[str, dict]) -> dict[str, str]:
    return {rid: r["catalogue_identifier"].split(".")[0] for rid, r in risks.items() if r["catalogue"] == "mit"}


def mit_targets(cfg: Config, crosswalks: list[dict], mit: dict[str, str]):
    e = eval_cfg(cfg)
    strict_p, lenient_p = set(e["strict_predicates"]), set(e["lenient_predicates"])
    same = defaultdict(set)
    for r in crosswalks:
        if r["predicate"] in strict_p:
            same[r["subject_nexus_id"]].add(r["object_nexus_id"])
            same[r["object_nexus_id"]].add(r["subject_nexus_id"])
    broader = defaultdict(set)
    for r in crosswalks:
        if r["predicate"] in lenient_p:
            s, o = r["subject_nexus_id"], r["object_nexus_id"]
            if r["predicate"] == "narrowMatch":
                s, o = o, s
            broader[s].add(o)

    def equivalents(rid: str) -> set[str]:
        out, todo = {rid}, [rid]
        while todo:
            for x in same.get(todo.pop(), ()):
                if x not in out:
                    out.add(x)
                    todo.append(x)
        return out
    strict, lenient = {}, {}

    def of(rid: str) -> tuple[set, set]:
        if rid not in strict:
            eq = equivalents(rid)
            subs = {x for x in eq if x in mit}
            up = {y for x in eq for y in broader.get(x, ()) if y in mit}
            strict[rid] = subs
            lenient[rid] = {mit[x] for x in subs | up}
        return strict[rid], lenient[rid]
    return of


def ratio(a: int, b: int) -> str:
    return f"{a / b:.3f}" if b else ""


def run_evaluate(cfg: Config, vocab: Vocab | None = None, accepted_only: bool = False) -> dict:
    from .check import detect
    from .stages import incident_subsets
    vocab = vocab or Vocab()
    subsets = incident_subsets(cfg)
    if float(eval_cfg(cfg)["test_fraction"]) <= 0:
        raise SystemExit("evaluate: set evaluation.test_fraction in config.yaml (for example 0.2)")
    incidents = {r["incident_id"]: r for r in read_csv(cfg.path("incidents"))}
    profiles = [p for p in (json.loads(x) for x in out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8").splitlines() if x)]
    held = test_ids(cfg)
    test = [p for p in profiles if p["incident_id"] in held]
    labelled = [p for p in test if p["incident_id"] in incidents]
    if accepted_only:
        motifs = [m for m in accepted_mod.load(cfg, vocab, {}) if not m["deprecated"]]
    else:
        path = out_file(cfg, "motifs.jsonl")
        motifs = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x] if path.exists() else []
    leaked = sorted({m["motif_key"] for m in motifs for s in m["answer"].get("support", [])
                     if s in held})
    risks = {r["nexus_id"]: r for r in read_csv(cfg.path("risks"))}
    cw_path = cfg.path("crosswalks") if "crosswalks" in cfg["paths"] else Path()
    mit = mit_domains(risks)
    targets = mit_targets(cfg, read_csv(cw_path) if cw_path.is_file() else [], mit)
    fired = detect(vocab, labelled, motifs, risks) if labelled and motifs else {}
    labels = {p["incident_id"]: set(incidents[p["incident_id"]]["mit_risk_ids"].split()) for p in labelled}
    det_rows, per_motif = [], []
    found_s, found_l = defaultdict(set), defaultdict(set)
    tot = defaultdict(int)
    sub_tot = defaultdict(lambda: defaultdict(int))
    for m in sorted(motifs, key=lambda m: m["motif_key"]):
        rid = m["answer"]["risk_id"]
        subs, doms = targets(rid)
        mapped = bool(subs or doms)
        hits = sorted(fired.get(m["motif_key"], set()))
        cs = cl = 0
        for i in hits:
            s_ok = bool(subs & labels[i])
            l_ok = bool(doms & {mit.get(x, "") for x in labels[i]})
            cs, cl = cs + s_ok, cl + l_ok
            if mapped:
                t = sub_tot[subsets.get(i, "unknown")]
                t["detections"] += 1
                t["correct_strict"] += s_ok
                t["correct_lenient"] += l_ok
            if s_ok:
                found_s[i] |= subs & labels[i]
            if l_ok:
                found_l[i] |= doms
            det_rows.append({"incident_id": i, "subset": subsets.get(i, ""), "motif_id": m["motif_key"], "risk_id": rid,
                             "mit_labels": " ".join(sorted(labels[i])), "correct_strict": "yes" if s_ok else "no",
                             "correct_lenient": "yes" if l_ok else "no"})
        if mapped:
            tot["detections"] += len(hits)
            tot["correct_strict"] += cs
            tot["correct_lenient"] += cl
        per_motif.append({"motif_id": m["motif_key"], "risk_id": rid, "mit_subdomains": " ".join(sorted(subs)),
                          "mit_domains": " ".join(sorted(doms)), "detections": len(hits),
                          "correct_strict": cs if mapped else "", "correct_lenient": cl if mapped else "",
                          "precision_strict": ratio(cs, len(hits)) if mapped else "no MIT match",
                          "precision_lenient": ratio(cl, len(hits)) if mapped else "no MIT match"})
    n_labels = sum(len(v) for v in labels.values())
    n_domains = sum(len({mit.get(x, "") for x in v}) for v in labels.values())
    rec_s = sum(len(v) for v in found_s.values())
    rec_l = sum(len(v & {mit.get(x, "") for x in labels[i]}) for i, v in found_l.items())
    by_subset = {}
    for sub in sorted({subsets.get(p["incident_id"], "unknown") for p in labelled}):
        ids = [p["incident_id"] for p in labelled if subsets.get(p["incident_id"], "unknown") == sub]
        doms_of = {i: {mit.get(x, "") for x in labels[i]} for i in ids}
        t = sub_tot[sub]
        by_subset[sub] = {
            "test_incidents_with_mit_labels": len(ids), "detections_with_mit_match": t["detections"],
            "precision_strict": ratio(t["correct_strict"], t["detections"]),
            "precision_lenient": ratio(t["correct_lenient"], t["detections"]),
            "recall_strict": ratio(sum(len(found_s.get(i, ())) for i in ids), sum(len(labels[i]) for i in ids)),
            "recall_lenient": ratio(sum(len(found_l.get(i, set()) & doms_of[i]) for i in ids),
                                    sum(len(doms_of[i]) for i in ids))}
    write_csv(out_file(cfg, "evaluation_motifs.csv"), MOTIF_COLS, per_motif)
    write_csv(out_file(cfg, "evaluation_detections.csv"), DETECTION_COLS, det_rows)
    write_csv(out_file(cfg, "test_incidents.csv"), ["incident_id", "source", "subset", "mit_labels"],
              [{"incident_id": p["incident_id"], "source": incidents.get(p["incident_id"], {}).get("source", ""),
                "subset": subsets.get(p["incident_id"], ""),
                "mit_labels": incidents.get(p["incident_id"], {}).get("mit_risk_ids", "")} for p in test])
    summary = {"motifs": "accepted" if accepted_only else "candidates", "evaluation": eval_cfg(cfg),
               "test_incidents_profiled": len(test), "test_incidents_with_mit_labels": len(labelled),
               "excluded_without_mit_labels": len(test) - len(labelled),
               "motifs_evaluated": len(motifs),
               "motifs_without_mit_match": sum(1 for r in per_motif if r["precision_strict"] == "no MIT match"),
               "motifs_built_from_test_incidents": leaked,
               "detections_with_mit_match": tot["detections"],
               "precision_strict": ratio(tot["correct_strict"], tot["detections"]),
               "precision_lenient": ratio(tot["correct_lenient"], tot["detections"]),
               "recall_strict": ratio(rec_s, n_labels), "recall_lenient": ratio(rec_l, n_domains),
               "mit_labels": n_labels, "mit_domains": n_domains, "by_subset": by_subset}
    out_file(cfg, "evaluation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
