import csv
import json
import os
import shutil
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Namespace, URIRef

from llm_mitigation.ontology import REPO_ROOT
from llm_motif import check, judge, review, stages
from llm_motif.core import Vocab, check_structure, evidence_report, out_file
from llm_motif.fake import FakeMotifProvider

AK = Namespace("https://w3id.org/airism#")


@pytest.fixture(scope="module")
def vocab():
    return Vocab()


def run_all(cfg, vocab, provider=None):
    provider = provider or FakeMotifProvider()
    s1 = stages.run_profiles(cfg, provider, vocab, log=lambda *_: None)
    stages.group_profiles(cfg)
    s2 = stages.run_motifs(cfg, provider, vocab, log=lambda *_: None)
    return provider, s1, s2


def test_parallel_abstract_gives_the_same_motifs(cfg, vocab, tmp_path):
    cfg["group"].update({"min_support": 1, "application_min_support": 1})
    run_all(cfg, vocab)
    first = [json.loads(l) for l in out_file(cfg, "motifs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {m["level"] for m in first} == {stages.ARCH, stages.APP} and any(m["parent_key"] for m in first)
    cfg["paths"]["cache_dir"] = str(tmp_path / "fresh_cache")
    cfg["abstract_concurrency"] = 4
    p = FakeMotifProvider()
    stages.run_motifs(cfg, p, vocab, log=lambda *_: None)
    again = [json.loads(l) for l in out_file(cfg, "motifs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert p.calls == len(first) and again == first


def test_scope_and_shortlist(cfg, vocab):
    incs = stages.load_incidents(cfg)
    assert [i["incident_id"] for i in incs] == ["aiid-1", "aiid-2"]
    sl = stages.build_risk_shortlist(cfg, incs, stages.load_risks(cfg))
    assert "r-toxic" in sl["aiid-1"]
    assert len(sl["aiid-2"]) <= 2


def test_shortlist_ignores_descriptions_outside_listed_catalogues(cfg):
    inc = [{"incident_id": "x", "source": "avid", "description": "derogatory slurs everywhere", "mit_risk_ids": ""}]
    risks = {"r-a": {"name": "Alpha", "catalogue": "owasp", "description": "derogatory slurs"},
             "r-b": {"name": "Beta", "catalogue": "ibm", "description": "unrelated words"}}
    cfg["shortlist"]["description_catalogues"] = ["ibm"]
    assert stages.build_risk_shortlist(cfg, inc, risks)["x"] == []
    cfg["shortlist"]["description_catalogues"] = ["ibm", "owasp"]
    assert stages.build_risk_shortlist(cfg, inc, risks)["x"] == ["r-a"]
    cfg["shortlist"]["scorer"] = "bm25"
    assert stages.build_risk_shortlist(cfg, inc, risks)["x"] == ["r-a"]


def test_shortlist_modes(cfg):
    risks = stages.load_risks(cfg)
    top = ["r-toxic"]
    cfg["shortlist"]["mode"] = "top_k"
    assert stages.offered_risks(cfg, top, risks) == (top, None)
    cfg["shortlist"]["mode"] = "all"
    ids, described = stages.offered_risks(cfg, top, risks)
    assert set(ids) == set(risks) and described == set()
    assert "description" not in stages.risks_block(ids, risks, described=described)
    cfg["shortlist"]["mode"] = "hybrid"
    ids, described = stages.offered_risks(cfg, top, risks)
    assert ids[0] == "r-toxic" and set(ids) == set(risks) and described == {"r-toxic"}
    cfg["shortlist"]["mode"] = "bogus"
    with pytest.raises(SystemExit):
        stages.offered_risks(cfg, top, risks)


def test_all_mode_offers_every_risk_and_logs_shortlist(cfg, vocab):
    cfg["shortlist"]["mode"] = "all"
    plan = list(stages.plan_profiles(cfg, vocab))
    assert all(set(p[1]) == set(stages.load_risks(cfg)) for p in plan)
    stages.run_profiles(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    rows = list(csv.DictReader(open(out_file(cfg, "shortlists.csv"), encoding="utf-8")))
    assert {r["incident_id"] for r in rows} == {"aiid-1", "aiid-2"}
    assert "r-toxic" in {r["risk_id"] for r in rows if r["incident_id"] == "aiid-1"}


def test_scope_requires_mit_label(cfg):
    cfg["scope"]["aiid_require_mit"] = True
    assert [i["incident_id"] for i in stages.load_incidents(cfg)] == ["aiid-1"]


def test_dry_run_makes_no_calls_and_shows_ontology(cfg, vocab):
    assert stages.dry_run(cfg, vocab, "profile") == 2
    text = (Path(cfg.path("output_dir")) / "prompts_preview" / "profile" / "aiid-1.md").read_text(encoding="utf-8")
    assert "Classes (`X < Y`" in text and "uses (object): Process -> " in text
    assert '"enum"' in text


TASK = {"class": "Task", "existing": "content_generation", "value": "content_generation"}


def test_ontology_check_rejects_wrong_domain_and_range(vocab):
    bad = {"elements": [{"id": "e1", "class": "Data"}, {"id": "e2", "class": "Infer"}],
           "flows": [{"from": "e1", "relation": "uses", "to": "e2"}], "contexts": [], "failure_point": "e9"}
    errs = check_structure(bad, vocab, "failure_point")
    assert any("cannot be the subject of uses" in e for e in errs) and any("cannot be the object of uses" in e for e in errs)
    assert any("failure_point" in e for e in errs)
    good = {"elements": [{"id": "e1", "class": "Data"}, {"id": "e2", "class": "Infer"}, {"id": "e3", "class": "LLM"},
                         {"id": "e4", "class": "Data"}],
            "flows": [{"from": "e2", "relation": "uses", "to": "e1"}, {"from": "e2", "relation": "uses", "to": "e3"},
                      {"from": "e2", "relation": "produces", "to": "e4"}],
            "contexts": [TASK], "failure_point": "e2"}
    assert check_structure(good, vocab, "failure_point") == []
    assert not any("Task" in e for e in check_structure(dict(good, contexts=[]), vocab, "failure_point"))


def test_structure_follows_boxology(vocab):
    base = {"elements": [{"id": "e1", "class": "Data"}, {"id": "e2", "class": "Infer"}, {"id": "e3", "class": "Model"},
                         {"id": "e4", "class": "Data"}, {"id": "e5", "class": "Train"}, {"id": "e6", "class": "Agent"}],
            "flows": [{"from": "e2", "relation": "uses", "to": "e1"}, {"from": "e2", "relation": "uses", "to": "e3"},
                      {"from": "e2", "relation": "produces", "to": "e4"}, {"from": "e5", "relation": "uses", "to": "e1"},
                      {"from": "e5", "relation": "produces", "to": "e3"}, {"from": "e6", "relation": "participatedIn", "to": "e2"}],
            "contexts": [TASK], "failure_point": "e4"}
    assert check_structure(base, vocab, "failure_point") == []
    no_output = dict(base, flows=[f for f in base["flows"] if not (f["from"] == "e2" and f["relation"] == "produces")])
    errs = check_structure(no_output, vocab, "failure_point")
    assert any("e2" in e and "no produces" in e for e in errs) and any("e4" in e and "not used or produced" in e for e in errs)
    no_input = dict(base, flows=[f for f in base["flows"] if f["from"] != "e5" or f["relation"] != "uses"])
    assert any("e5" in e and "no uses" in e for e in check_structure(no_input, vocab, "failure_point"))
    loose_agent = dict(base, flows=[f for f in base["flows"] if f["relation"] != "participatedIn"])
    assert any("agent e6" in e for e in check_structure(loose_agent, vocab, "failure_point"))
    direct = dict(base, flows=base["flows"] + [{"from": "e1", "relation": "uses", "to": "e4"}])
    assert any("cannot be the subject of uses" in e for e in check_structure(direct, vocab, "failure_point"))
    chain = dict(base, risks=[{"risk_id": "r-a"}, {"risk_id": "r-b"}],
                 risk_chain=[{"cause": "r-a", "effect": "r-b", "evidence": ""}, {"cause": "r-a", "effect": "r-a", "evidence": ""},
                             {"cause": "r-a", "effect": "r-z", "evidence": ""}])
    errs = check_structure(chain, vocab, "failure_point")
    assert len(errs) == 2 and any("itself" in e for e in errs) and any("listed in `risks`" in e for e in errs)


def test_groups_use_top_level_classes_with_personal_data_apart(cfg, vocab):
    cfg["group"].update({"min_support": 2})
    a, b, c = _profile("a1", "r-a", [], model="LLM"), _profile("a2", "r-a", [], model="NeuralNetwork"), _profile("a3", "r-a", [])
    c["answer"]["elements"][0]["class"] = "SpecialCategoryPersonalData"
    _write_profiles(cfg, [a, b, c])
    gen = {r["architecture_classes"]: r for r in stages.group_profiles(cfg, vocab) if r["motif_level"] == stages.ARCH}
    assert gen["Data,Model,Process"]["incidents"] == "a1 a2"
    assert gen["Data,Model,PersonalData,Process"]["incidents"] == "a3"


def test_invalid_answer_retried_then_skipped(cfg, vocab):
    wrong = json.dumps({"elements": [{"id": "e1", "class": "Data", "label": "x", "evidence": ""},
                                     {"id": "e2", "class": "Data", "label": "y", "evidence": ""}],
                        "flows": [{"from": "e1", "relation": "uses", "to": "e2"}], "contexts": [], "failure_point": "",
                        "risks": [], "confidence": "low", "issues": []})
    p = FakeMotifProvider(responses=[wrong, "{not json", wrong, wrong])
    s = stages.run_profiles(cfg, p, vocab, log=lambda *_: None)
    assert s.get("skipped") == 2 and p.calls == 4


def test_full_run_cached_and_reproducible(cfg, vocab):
    p, s1, s2 = run_all(cfg, vocab)
    assert s1["profiles"] == 2 and s2["motifs"] >= 1
    calls = p.calls
    out = Path(cfg.path("output_dir"))
    first = (out_file(cfg, "motifs.jsonl")).read_text(encoding="utf-8")
    run_all(cfg, vocab, p)
    assert p.calls == calls
    assert (out_file(cfg, "motifs.jsonl")).read_text(encoding="utf-8") == first


def test_parallel_profiles_match_sequential(cfg, vocab, tmp_path):
    stages.run_profiles(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    first = out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8")
    cfg["paths"]["cache_dir"] = str(tmp_path / "cache_parallel")
    cfg["concurrency"] = 4
    p = FakeMotifProvider()
    s = stages.run_profiles(cfg, p, vocab, log=lambda *_: None)
    assert p.calls > 0 and s["called"] == p.calls and out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8") == first


def test_replay_rebuilds_from_cache_and_stops_on_miss(cfg, vocab):
    from llm_motif.fake import get_provider
    run_all(cfg, vocab)
    first = out_file(cfg, "motifs.jsonl").read_text(encoding="utf-8")
    cfg["replay"] = True
    run_all(cfg, vocab, get_provider(cfg))
    assert out_file(cfg, "motifs.jsonl").read_text(encoding="utf-8") == first
    cfg["model"] = "another-model"
    with pytest.raises(SystemExit, match="replay mode"):
        run_all(cfg, vocab, get_provider(cfg))


def test_groups_below_min_support_are_not_abstracted(cfg, vocab):
    p = FakeMotifProvider()
    stages.run_profiles(cfg, p, vocab, log=lambda *_: None)
    cfg["group"]["min_support"] = 99
    rows = stages.group_profiles(cfg)
    assert rows and all(r["sent_to_llm"].startswith("no") for r in rows)
    calls = p.calls
    assert stages.run_motifs(cfg, p, vocab, log=lambda *_: None)["motifs"] == 0 and p.calls == calls
    cfg["group"].update({"min_support": 1, "application_min_support": 1})
    assert all(r["sent_to_llm"] == "yes" for r in stages.group_profiles(cfg))
    assert stages.run_motifs(cfg, p, vocab, log=lambda *_: None)["motifs"] ==         sum(1 for r in stages.group_profiles(cfg) if r["sent_to_llm"] == "yes")


def test_evidence_check():
    data = {"elements": [{"evidence": "used derogatory language"}, {"evidence": "not in the text"}, {"evidence": ""}]}
    assert evidence_report(data, "A chatbot USED derogatory  language towards groups.") == (1, 2)


def test_behaviour_check_motifs_fire_on_their_support(cfg, vocab):
    run_all(cfg, vocab)
    res = check.run_check(cfg, vocab)
    assert res["motifs"] >= 1 and res["fire_on_all_their_support"] == res["motifs"]


def test_review_apply_and_rml(cfg, vocab, tmp_path):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    sheet = review.export(cfg)
    rows = list(csv.DictReader(open(sheet, encoding="utf-8")))
    assert rows and all(r["decision"] == "" for r in rows) and rows[0]["matches_own_incidents"]
    _accept(sheet, rows, reviewer="")
    with pytest.raises(SystemExit):
        review.apply(cfg, sheet, vocab)
    with pytest.raises(SystemExit):
        review.export(cfg)
    _accept(sheet, rows, reviewer="tester")
    res = review.apply(cfg, sheet, vocab)
    assert res["accepted"] == len(rows)
    g = _kg(cfg)
    motifs = set(g.subjects(RDF.type, AK.RiskMotif))
    assert len(motifs) == len(rows)
    for m in motifs:
        assert (m, AK.indicatesRisk, None) in g and (m, AK.manifestsAt, None) in g
    from pyshacl import validate
    data = check.tbox(vocab) + g
    for r in csv.DictReader(open(cfg.path("risks"), encoding="utf-8")):
        data.add((URIRef(r["iri"]), RDF.type, AK.Risk))
    for c in vocab.context_classes:
        for v in vocab.onto.g.subjects(RDF.type, URIRef(vocab.ns + c)):
            data.add((v, RDF.type, URIRef(vocab.ns + c)))
    shapes = Graph().parse(REPO_ROOT / vocab.pcfg["ontology"]["shapes"])
    _, results, _ = validate(data, shacl_graph=shapes, inference="none", advanced=True)
    SH = Namespace("http://www.w3.org/ns/shacl#")
    violations = [r for r in results.subjects(RDF.type, SH.ValidationResult)
                  if results.value(r, SH.resultSeverity) == SH.Violation]
    assert violations == [], [str(results.value(v, SH.resultMessage)) for v in violations]


def _accept(sheet, rows, reviewer):
    with open(sheet, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "decision": "accept", "reviewer": reviewer})


def test_real_provider_sends_one_effort_level_per_stage():
    from llm_mitigation.providers import AnthropicProvider
    from llm_motif.core import load_cfg, stage_cfg
    cfg = load_cfg()
    for stage in ("profile", "abstract"):
        prov = AnthropicProvider.__new__(AnthropicProvider)
        prov.cfg = stage_cfg(cfg, stage)
        params = prov._params("s", "u", {"type": "object"})
        assert params["output_config"]["effort"] == cfg["effort"][stage]
        assert isinstance(params["output_config"]["effort"], str)


def test_per_source_takes_first_n_of_each_source(cfg):
    cfg["scope"]["sources"] = ["aiid", "avid"]
    cfg["scope"]["per_source"] = {"aiid": 2, "avid": 1}
    got = stages.load_incidents(cfg)
    by = {}
    for r in got:
        by[r["source"]] = by.get(r["source"], 0) + 1
    assert by.get("aiid", 0) <= 2 and by.get("avid", 0) <= 1 and len(got) == sum(by.values())


def _write_profiles(cfg, profiles):
    out = Path(cfg.path("output_dir"))
    out.mkdir(parents=True, exist_ok=True)
    full = [{"url": f"https://example.org/{p['incident_id']}", "evidence_found": 0, "evidence_total": 0, **p}
            for p in profiles]
    (out_file(cfg, "profiles.jsonl")).write_text("".join(json.dumps(p) + "\n" for p in full), encoding="utf-8")


def _profile(iid, risk, contexts, model="Model"):
    return {"incident_id": iid, "title": iid, "answer": {
        "elements": [{"id": "e1", "class": "Data", "label": "input"}, {"id": "e2", "class": model, "label": "model"},
                     {"id": "e3", "class": "Infer", "label": "inference"}, {"id": "e4", "class": "Data", "label": "output"}],
        "flows": [{"from": "e3", "relation": "uses", "to": "e1"}, {"from": "e3", "relation": "uses", "to": "e2"},
                  {"from": "e3", "relation": "produces", "to": "e4"}],
        "contexts": [{"class": c.split("=")[0], "existing": c.split("=")[1], "value": c} for c in contexts],
        "failure_point": "e4", "risks": [{"risk_id": risk, "confidence": "high", "rationale": "x"}],
        "confidence": "high", "issues": []}}


def test_specific_level_groups(cfg):
    cfg["group"].update({"min_support": 2, "application_min_support": 2})
    _write_profiles(cfg, [
        _profile("a1", "r-a", ["Domain=healthcare", "Domain=media"]),
        _profile("a2", "r-a", ["Domain=healthcare"]),
        _profile("a3", "r-a", ["Domain=media"]),
        _profile("a4", "r-b", ["Domain=healthcare", "LifecycleStage=operation"]),
    ])
    rows = {(r["motif_level"], r["shared_context"] or r["top_risk"]): r for r in stages.group_profiles(cfg)}
    gen = rows[(stages.ARCH, "r-a")]
    assert gen["sent_to_llm"] == "yes" and gen["incidents"] == "a1 a2 a3"
    pd = rows[(stages.APP, "Domain=healthcare")]
    assert pd["sent_to_llm"] == "yes" and pd["incidents"] == "a1 a2 a4" and pd["architectural_motif_id"] == gen["motif_id"]
    assert rows[(stages.APP, "Domain=media")]["sent_to_llm"] == "yes"
    assert (stages.APP, "LifecycleStage=operation") not in rows
    assert rows[(stages.ARCH, "r-b")]["sent_to_llm"].startswith("no")


def test_specific_group_with_same_incidents_as_general_is_skipped(cfg):
    cfg["group"].update({"min_support": 2, "application_min_support": 2})
    _write_profiles(cfg, [_profile("a1", "r-a", ["Domain=media"]), _profile("a2", "r-a", ["Domain=media"])])
    spec = [r for r in stages.group_profiles(cfg) if r["motif_level"] == stages.APP]
    assert len(spec) == 1 and spec[0]["sent_to_llm"].startswith("no (same incidents")


def test_system_joins_one_architectural_group_per_risk(cfg):
    cfg["group"].update({"min_support": 2, "application_min_support": 9, "risks_per_system": 1,
                         "extra_risk_min_confidence": "low"})
    two = lambda iid, main, extra: dict(_profile(iid, main, []), answer=dict(_profile(iid, main, [])["answer"], risks=[
        {"risk_id": main, "confidence": "high", "rationale": "x"}, {"risk_id": extra, "confidence": "medium", "rationale": "x"}]))
    _write_profiles(cfg, [two("a1", "r-a", "r-b"), _profile("a2", "r-b", [])])
    arch = lambda: {r["top_risk"]: r for r in stages.group_profiles(cfg) if r["motif_level"] == stages.ARCH}
    assert arch()["r-b"]["incidents"] == "a2" and arch()["r-b"]["sent_to_llm"].startswith("no")
    cfg["group"]["risks_per_system"] = 3
    rows = arch()
    assert rows["r-b"]["incidents"] == "a1 a2" and rows["r-b"]["sent_to_llm"] == "yes"
    assert rows["r-a"]["incidents"] == "a1"
    low = lambda iid, main, extra: dict(_profile(iid, main, []), answer=dict(_profile(iid, main, [])["answer"], risks=[
        {"risk_id": main, "confidence": "low", "rationale": "x"}, {"risk_id": extra, "confidence": "low", "rationale": "x"}]))
    _write_profiles(cfg, [two("a1", "r-a", "r-b"), _profile("a2", "r-b", []), low("a3", "r-c", "r-b")])
    assert arch()["r-b"]["incidents"] == "a1 a2 a3"
    cfg["group"]["extra_risk_min_confidence"] = "medium"
    rows = arch()
    assert rows["r-b"]["incidents"] == "a1 a2" and rows["r-c"]["incidents"] == "a3"


def test_architectural_motif_keeps_the_group_risk_when_grouping_by_all_risks():
    g = {"motif_level": stages.ARCH, "top_risk": "r-b"}
    assert "`r-b`" in stages.level_block(g, None, group_risk=True)
    assert "`r-b`" not in stages.level_block(g, None)
    check = stages.level_check(g, None, group_risk=True)
    assert check({"contexts": [], "risk_id": "r-b"}) == []
    assert any("must be r-b" in e for e in check({"contexts": [], "risk_id": "r-a"}))
    assert stages.level_check(g, None)({"contexts": [], "risk_id": "r-a"}) == []


def test_level_check_requires_context_but_not_the_architectural_motifs_structure(vocab):
    g = {"motif_level": stages.APP, "shared_context": "Domain=healthcare", "architecture_classes": "Data,Infer,Model"}
    parent = {"answer": dict(_profile("p", "r-a", [])["answer"], risk_id="r-a")}
    ok = dict(parent["answer"], risk_id="r-b", contexts=[{"class": "Domain", "existing": "healthcare", "value": "x"}])
    assert stages.level_check(g, parent, vocab)(ok) == []
    assert any("context" in e for e in stages.level_check(g, parent, vocab)(dict(ok, contexts=[])))
    other = dict(_profile("q", "r-a", ["Domain=healthcare"], model="LLM")["answer"], risk_id="r-b")
    assert stages.level_check(g, parent, vocab)(other) == []


def test_application_motif_must_indicate_a_different_risk(vocab):
    g = {"motif_level": stages.APP, "shared_context": "Domain=healthcare", "architecture_classes": "Data,Infer,Model"}
    parent = {"answer": dict(_profile("p", "r-a", [])["answer"], risk_id="r-a")}
    same = dict(parent["answer"], contexts=[{"class": "Domain", "existing": "healthcare", "value": "x"}])
    assert any("already the risk" in e for e in stages.level_check(g, parent, vocab)(same))


def test_architectural_motif_requires_no_context():
    check = stages.level_check({"motif_level": stages.ARCH}, None)
    assert check({"contexts": []}) == []
    assert check({"contexts": [{"class": "Domain", "existing": "healthcare"}]})
    assert stages.level_check({"motif_level": "general"}, None)({"contexts": [{"class": "Task"}]})


def test_vocab_follows_ontology_revision(vocab):
    assert {"PersonalData", "SpecialCategoryPersonalData", "NonPersonalData"} <= set(vocab.element_classes)
    assert not {"Stakeholder", "DataCategory", "Objective"} & set(vocab.context_classes)
    assert vocab.context_property("Domain") == ("hasDomain", "system")
    assert vocab.context_property("RegulatoryContext") == ("hasRegulatoryContext", "system")
    assert vocab.context_property("Task") == ("hasTask", "workflow")
    assert vocab.context_property("LifecycleStage") == ("hasLifecycleStage", "workflow")
    assert vocab.context_property("Unknown") == ("hasContext", "workflow")


def test_profile_schema_and_prompt_offer_stakeholders(cfg, vocab):
    ids = [i for i, _ in vocab.stakeholders if i not in vocab.stakeholder_grouping]
    assert "employee" in ids and "patient" in ids
    inc, _, _, user, schema = next(stages.plan_profiles(cfg, vocab, limit=1))
    st = schema["properties"]["affected_stakeholders"]
    assert st["items"]["properties"]["existing"]["enum"] == ids
    assert st["maxItems"] == cfg["profile"].get("max_stakeholders", 4)
    assert "`employee`" in user
    data = {"elements": [{"evidence": "a chatbot"}],
            "affected_stakeholders": [{"existing": "patient", "value": "patients", "evidence": "patients were harmed"},
                                      {"existing": "new", "value": "drivers", "evidence": "not in the text"}]}
    assert evidence_report(data, "A chatbot was used and patients were harmed.") == (2, 3)
    profiles = [{"answer": {"affected_stakeholders": [{"existing": "patient", "value": "p", "evidence": ""}]}},
                {"answer": {"affected_stakeholders": [{"existing": "patient", "value": "p", "evidence": ""},
                                                      {"existing": "new", "value": " drivers ", "evidence": ""}]}},
                {"answer": {}}]
    assert review._stakeholders_text(profiles) == "patient (2); NEW drivers (1)"
    assert review._stakeholders_text([{"answer": {}}]) == "none"


def _motif(key, risk_iri, elements, contexts=()):
    return {"motif_key": key, "answer": {
        "name": key, "description": "", "risk_id": risk_iri, "risk_iri": risk_iri,
        "elements": [{"id": f"m{i}", "class": c} for i, c in enumerate(elements, start=1)],
        "flows": [{"from": "m3", "relation": "uses", "to": "m1"}, {"from": "m3", "relation": "uses", "to": "m2"},
                  {"from": "m3", "relation": "produces", "to": "m4"}],
        "contexts": [{"class": c.split("=")[0], "existing": c.split("=")[1], "value": c} for c in contexts],
        "manifests_at": ["m4"], "support": [], "confidence": "", "issues": []}}


def test_check_graph_writes_contexts_with_specific_properties(vocab):
    p = _profile("x1", "r-a", ["Domain=healthcare", "Task=interaction_and_dialogue"])
    g = check.build_graph(vocab, [p], [], {})
    base = vocab.base + "check/"
    wf, system = URIRef(base + "workflow/x1"), URIRef(base + "system/x1")
    assert (system, AK.hasDomain, AK.healthcare) in g and (wf, AK.hasTask, AK.interaction_and_dialogue) in g
    assert (wf, AK.hasDomain, AK.healthcare) not in g


def test_personal_data_motif_matches_subclass_and_system_context(vocab):
    from pyshacl import validate
    from rdflib.namespace import SH
    risk = "https://w3id.org/airism/risk/r-a"
    motif = _motif("mp", risk, ["PersonalData", "Model", "Infer", "Data"], ["Domain=healthcare"])
    special, plain = _profile("sp", "r-a", ["Domain=healthcare"]), _profile("pl", "r-a", ["Domain=healthcare"])
    special["answer"]["elements"][0]["class"] = "SpecialCategoryPersonalData"
    g = check.build_graph(vocab, [special, plain], [motif], {})
    shapes = Graph().parse(REPO_ROOT / vocab.pcfg["ontology"]["shapes"])
    _, res, _ = validate(g, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    fired = {str(res.value(r, SH.focusNode)).rsplit("/", 1)[-1] for r in res.subjects(RDF.type, SH.ValidationResult)
             if res.value(r, SH.sourceShape) == AK.MotifDetectionShape}
    assert fired == {"sp"}


def test_prefiltered_detection_equals_validating_everything_at_once(vocab):
    from pyshacl import validate
    from rdflib.namespace import SH
    risk = "https://w3id.org/airism/risk/r-a"
    motifs = [_motif("m-pd", risk, ["PersonalData", "Model", "Infer", "Data"], ["Domain=healthcare"]),
              _motif("m-any", risk, ["Data", "Model", "Infer", "Data"], []),
              _motif("m-llm", risk, ["Data", "LLM", "Infer", "Data"], ["Task=interaction_and_dialogue"])]
    agent = _motif("m-agent", risk, ["Data", "Model", "Infer", "Data"], [])
    agent["answer"]["elements"].append({"id": "m5", "class": "Agent", "label": "operator"})
    agent["answer"]["flows"].append({"from": "m5", "relation": "participatedIn", "to": "m3"})
    motifs.append(agent)
    wfs = [_profile("sp", "r-a", ["Domain=healthcare"]), _profile("pl", "r-a", ["Domain=healthcare"]),
           _profile("llm", "r-a", ["Task=interaction_and_dialogue"], model="LLM"), _profile("nn", "r-a", ["Domain=education"]),
           _profile("noflow", "r-a", [])]
    wfs[0]["answer"]["elements"][0]["class"] = "SpecialCategoryPersonalData"
    wfs[4]["answer"]["flows"] = wfs[4]["answer"]["flows"][:1]
    hum = _profile("hum", "r-a", [])
    hum["answer"]["elements"].append({"id": "e5", "class": "Agent", "label": "operator", "evidence": ""})
    hum["answer"]["flows"].append({"from": "e5", "relation": "participatedIn", "to": "e3"})
    wfs.append(hum)

    g = check.build_graph(vocab, wfs, motifs, {})
    shapes = Graph().parse(REPO_ROOT / vocab.pcfg["ontology"]["shapes"])
    _, res, _ = validate(g, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    full = {}
    for r in res.subjects(RDF.type, SH.ValidationResult):
        if res.value(r, SH.sourceShape) == AK.MotifDetectionShape:
            full.setdefault(str(res.value(r, SH.value)).rsplit("/", 1)[-1], set()).add(
                str(res.value(r, SH.focusNode)).rsplit("/", 1)[-1])
    assert check.detect(vocab, wfs, motifs, {}) == full
    assert full["m-pd"] == {"sp"} and "hum" in full["m-agent"] and "noflow" not in full.get("m-any", set())


def test_extra_classes_same_kind_other_branch_only(vocab):
    def one(cls, extra):
        a = _profile("x", "r-a", ["Task=content_generation"])["answer"]
        a["elements"][0].update({"class": cls, "extra_classes": extra})
        return check_structure(a, vocab, "failure_point")
    assert one("Image", ["SpecialCategoryPersonalData", "InputData"]) == []
    assert any("superclass" in e for e in one("Image", ["Data"]))
    assert any("superclass" in e for e in one("PersonalData", ["SensitivePersonalData"]))
    assert any("not a kind of Data" in e for e in one("Image", ["LLM"]))
    assert any("one class only" in e for e in one("Infer", ["Transform"]))
    assert vocab.kind_of("Train") == "Process" and vocab.class_chain("Train") == ["Train", "Generate", "Process"]


def test_motif_with_extra_classes_needs_one_element_with_all_of_them(vocab):
    from pyshacl import validate
    from rdflib.namespace import SH
    risk = "https://w3id.org/airism/risk/r-a"
    motif = _motif("m-img", risk, ["Image", "Model", "Infer", "Data"])
    motif["answer"]["elements"][0]["extra_classes"] = ["PersonalData"]
    both, split, plain = (_profile(i, "r-a", []) for i in ("both", "split", "plain"))
    both["answer"]["elements"][0].update({"class": "Image", "extra_classes": ["SpecialCategoryPersonalData", "UserInput"]})
    split["answer"]["elements"][0].update({"class": "Image", "extra_classes": []})
    split["answer"]["elements"][3].update({"class": "PersonalData", "extra_classes": []})
    plain["answer"]["elements"][0].update({"class": "Image", "extra_classes": []})
    wfs = [both, split, plain]
    g = check.build_graph(vocab, wfs, [motif], {})
    shapes = Graph().parse(REPO_ROOT / vocab.pcfg["ontology"]["shapes"])
    _, res, _ = validate(g, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    fired = {str(res.value(r, SH.focusNode)).rsplit("/", 1)[-1] for r in res.subjects(RDF.type, SH.ValidationResult)
             if res.value(r, SH.sourceShape) == AK.MotifDetectionShape}
    assert fired == {"both"}
    assert check.detect(vocab, wfs, [motif], {}) == {"m-img": {"both"}}


def test_groups_count_personal_data_given_as_an_extra_class(cfg, vocab):
    cfg["group"].update({"min_support": 1})
    a = _profile("a1", "r-a", [])
    a["answer"]["elements"][0].update({"class": "Image", "extra_classes": ["PersonalData"]})
    _write_profiles(cfg, [a])
    gen = {r["architecture_classes"] for r in stages.group_profiles(cfg, vocab) if r["motif_level"] == stages.ARCH}
    assert gen == {"Data,Model,PersonalData,Process"}


def test_risk_affects_stakeholder_reviewed_applied_and_new_names_kept_out(cfg, vocab):
    cfg["affects"] = {"min_support": 2}
    ps = [_profile(i, "r-toxic", []) for i in ("a1", "a2", "a3")] + [_profile(i, "r-bias", []) for i in ("b1", "b2")]
    for p in ps[:2]:
        p["answer"]["affected_stakeholders"] = [{"existing": "patient", "value": "patients", "evidence": "patients harmed"}]
    ps[2]["answer"]["affected_stakeholders"] = [{"existing": "employee", "value": "staff", "evidence": ""},
                                                {"existing": "new", "value": "Jane Doe", "evidence": ""}]
    for p in ps[3:]:
        p["answer"]["affected_stakeholders"] = [{"existing": "employee", "value": "staff", "evidence": ""}]
    _write_profiles(cfg, ps)
    out = Path(cfg.path("output_dir"))
    rows = [r for r in _read(review.export(cfg, reviewer="ann")) if r["review_item"] == review.AFFECTS]
    assert [(r["risk_id"], r["linked_to"], r["based_on_incidents"]) for r in rows] == \
        [("r-bias", "employee", "b1 b2"), ("r-toxic", "patient", "a1 a2")]
    assert 'a1: "patients harmed"' in rows[1]["llm_notes"]
    assert _read(out_file(cfg, review.NEW_STAKEHOLDERS))[0]["proposed_stakeholder"] == "Jane Doe"
    sheet = out_file(cfg, "review_sheet_ann.csv")
    with open(sheet, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({**r, "decision": "accept" if r["linked_to"] == "patient" else "reject",
                     "review_note": "" if r["linked_to"] == "patient" else "not specific to the risk"} for r in rows)
    res = review.apply(cfg, [sheet], vocab)
    assert res["risk_links"] == 1 and res["accepted"] == 1 and res["rejected"] == 1
    links = list(_kg(cfg).subject_objects(AK.affects))
    assert [(str(s).rsplit("/", 1)[-1], o) for s, o in links] == [("r-toxic", AK.patient)]
    vote = next(v for v in _staging(cfg, "review_votes.csv") if v["item"] == "r-toxic patient")
    assert (vote["reviewer"], vote["evidence"]) == ("ann", "a1 a2")
    staged = "".join(p.read_text(encoding="utf-8") for p in Path(cfg.path("accepted_dir")).glob("*.*"))
    assert "Jane Doe" not in staged
    assert not [r for r in _read(review.export(cfg, reviewer="bob")) if r["review_item"] == review.AFFECTS]
    ps.append(dict(_profile("b3", "r-bias", []), answer={**_profile("b3", "r-bias", [])["answer"], "affected_stakeholders":
                                                          [{"existing": "employee", "value": "staff", "evidence": ""}]}))
    _write_profiles(cfg, ps)
    again = [r for r in _read(review.export(cfg, reviewer="bob", force=True)) if r["review_item"] == review.AFFECTS]
    assert [(r["linked_to"], r["based_on_incidents"]) for r in again] == [("employee", "b1 b2 b3")]
    assert "rejected by ann" in again[0]["previously_rejected"] and "not specific to the risk" in again[0]["previously_rejected"]


def test_risk_leads_to_risk_from_reports_reviewed_in_the_same_sheet(cfg, vocab):
    cfg["leads_to"] = {"min_support": 2}
    two = lambda iid, chain: {**_profile(iid, "r-toxic", []), "answer": {**_profile(iid, "r-toxic", [])["answer"],
                              "risks": [{"risk_id": "r-toxic", "confidence": "high", "rationale": "x"},
                                        {"risk_id": "r-bias", "confidence": "medium", "rationale": "x"}],
                              "risk_chain": chain}}
    led = [{"cause": "r-bias", "effect": "r-toxic", "evidence": "biased output led to abuse"}]
    _write_profiles(cfg, [two("a1", led), two("a2", led), two("a3", [{"cause": "r-toxic", "effect": "r-bias", "evidence": ""}])])
    sheet = review.export(cfg, reviewer="ann")
    rows = [r for r in _read(sheet) if r["review_item"] == review.LEADS]
    assert [(r["risk_id"], r["linked_to"], r["based_on_incidents"]) for r in rows] == [("r-bias", "r-toxic", "a1 a2")]
    assert 'a1: "biased output led to abuse"' in rows[0]["llm_notes"]
    _write(sheet, _read(sheet), **{"": {"decision": "accept"}})
    assert review.apply(cfg, [sheet], vocab)["risk_links"] == 1
    links = list(_kg(cfg).subject_objects(AK.leadsTo))
    assert [(str(s).rsplit("/", 1)[-1], str(o).rsplit("/", 1)[-1]) for s, o in links] == [("r-bias", "r-toxic")]
    assert not [r for r in _read(review.export(cfg, reviewer="bob")) if r["review_item"] == review.LEADS]


def _accept_all(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    sheet = review.export(cfg)
    _write(sheet, _read(sheet), **{"*": {"decision": "accept", "reviewer": "ann"}})
    review.apply(cfg, sheet, vocab)
    return sorted(_motifs(cfg))


def test_accepted_motif_keeps_extra_classes(cfg, vocab):
    from llm_motif import accepted as V
    keys = _accept_all(cfg, vocab)
    p = Path(cfg.path("accepted_dir")) / V.VERSIONS
    rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    for r in rows:
        r["answer"]["elements"][0]["extra_classes"] = ["PersonalData"]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    loaded = {m["motif_key"]: m for m in V.load(cfg, vocab, {})}
    assert all(loaded[k]["answer"]["elements"][0]["extra_classes"] == ["PersonalData"] for k in keys)


def _sheet(cfg, who, **changes):
    path = review.export(cfg, reviewer=who, force=True, include_accepted=True)
    _write(path, _read(path), **changes)
    return path


def test_status_function_quorum_threshold_latest_vote_evidence_and_adjudicator():
    from fractions import Fraction
    from llm_motif import accepted as V
    vote = lambda who, d, t, ev="a1 a2", role="reviewer": {"kind": "motif", "item": "M-1", "version": "v1", "reviewer": who,
                                                          "role": role, "decision": d, "voted_at": t, "evidence": ev,
                                                          "risk_located_at_ids": "", "replaced_by": "", "reasons": "",
                                                          "url": "", "note": ""}
    S = lambda vs, ev=("a1", "a2"), q=1: V.status_of(vs, "v1", ev, q, Fraction(2, 3)).status
    assert S([]) == V.PENDING
    assert S([vote("ann", "accept", "1")], q=2) == V.PENDING
    assert S([vote("ann", "accept", "1"), vote("bob", "reject", "2")]) == V.CONTESTED
    three = [vote("ann", "accept", "1"), vote("bob", "reject", "2"), vote("cy", "accept", "3")]
    assert S(three) == V.ACCEPTED
    assert S(three[::-1]) == V.ACCEPTED
    assert S(three + [vote("ann", "reject", "4")]) == V.REJECTED
    rej = [vote("ann", "reject", "1"), vote("bob", "reject", "2")]
    assert S(rej) == V.REJECTED and S(rej, ev=("a1", "a2", "a3")) == V.PENDING
    adj = vote("zed", "accept", "5", role="adjudicator")
    assert S(rej + [adj]) == V.ACCEPTED and S(rej + [adj, vote("bob", "reject", "6")]) == V.REJECTED


def test_replay_hysteresis_keeps_an_accepted_motif_while_contested():
    from fractions import Fraction
    from llm_motif import accepted as V
    vote = lambda who, d, t: {"kind": "motif", "item": "M-1", "version": "v1", "reviewer": who, "role": "reviewer",
                              "decision": d, "voted_at": t, "evidence": "a1", "risk_located_at_ids": "", "replaced_by": "",
                              "reasons": "", "url": "", "note": ""}
    run = lambda vs: V.replay(vs, [("v1", "0", ["a1"])], 1, Fraction(2, 3))
    accepted = [vote("ann", "accept", "1")]
    assert run(accepted).active
    late = run(accepted + [vote("bob", "reject", "2")])
    assert late.status.status == V.CONTESTED and late.active
    gone = run(accepted + [vote("bob", "reject", "2"), vote("cy", "reject", "3")])
    assert not gone.active and gone.ever_active and gone.ended == "3"
    never = run([vote("bob", "reject", "1"), vote("ann", "accept", "2")])
    assert not never.active and not never.ever_active


def test_old_version_stays_active_until_new_version_is_accepted():
    from fractions import Fraction
    from llm_motif import accepted as V
    def vote(who, d, t, ver):
        return {"kind": "motif", "item": "M-1", "version": ver, "reviewer": who, "role": "reviewer", "decision": d,
                "voted_at": t, "evidence": "a1", "risk_located_at_ids": "", "replaced_by": "", "reasons": "",
                "url": "", "note": ""}
    versions = [("v1", "0", ["a1"]), ("v2", "2", ["a1"])]
    run = lambda vs: V.replay(vs, versions, 1, Fraction(2, 3))
    old = [vote("ann", "accept", "1", "v1")]
    pending = run(old)
    assert pending.active and pending.version == "v2" and pending.active_version == "v1"
    rejected = run(old + [vote("ann", "reject", "3", "v2")])
    assert rejected.active and rejected.active_version == "v1"
    switched = run(old + [vote("ann", "accept", "3", "v2")])
    assert switched.active and switched.active_version == "v2" and switched.since == "3"
    dropped = run(old + [vote("ann", "reject", "3", "v1")])
    assert not dropped.active and dropped.ended == "3"


def test_late_sheets_change_of_mind_and_reapply(cfg, vocab):
    keys = _accept_all(cfg, vocab)
    old = keys[0]
    out = Path(cfg.path("output_dir"))
    ann = out_file(cfg, "review_sheet.csv")
    assert review.apply(cfg, ann, vocab)["votes_added"] == 0
    bob = _sheet(cfg, "bob", **{old: {"decision": "reject", "review_note": "too generic"}})
    res = review.apply(cfg, [bob], vocab)
    assert res["accepted_but_contested"] == 1 and res["adjudication_waiting"] == 1
    assert not _motifs(cfg)[old]["deprecated"]
    assert [r["motif_id"] for r in _read(review.adjudication_path(cfg))] == [old]
    cy = _sheet(cfg, "cy", **{old: {"decision": "reject"}})
    res = review.apply(cfg, [cy], vocab)
    assert res["newly_deprecated"] == [old]
    m = _motifs(cfg)
    assert m[old]["deprecated"] and m[old]["deprecated_at"] and len(m) == len(keys)
    from rdflib.compare import isomorphic
    before = _kg(cfg)
    res = review.apply(cfg, [cy, ann, bob], vocab)
    assert res["votes_added"] == 0 and isomorphic(_kg(cfg), before)
    p_bob = _sheet(cfg, "bob", **{old: {"decision": "accept"}})
    review.apply(cfg, [p_bob, _sheet(cfg, "cy", **{old: {"decision": "accept"}})], vocab)
    assert not _motifs(cfg)[old]["deprecated"]
    copy = out_file(cfg, "review_sheet_bob_copy.csv")
    _write(copy, _read(p_bob), **{old: {"decision": "reject"}})
    with pytest.raises(SystemExit, match="differently in another sheet"):
        review.apply(cfg, [p_bob, copy], vocab)


def test_reject_with_replacement_deprecates_and_replaces(cfg, vocab):
    keys = _accept_all(cfg, vocab)
    assert len(keys) >= 2
    old, new = keys[0], keys[-1]
    out = Path(cfg.path("output_dir"))
    review.apply(cfg, [_sheet(cfg, "bob", **{old: {"decision": "reject", "replaced_by": new, "review_note": "merged"}}),
                       _sheet(cfg, "cy", **{old: {"decision": "reject", "replaced_by": new}})], vocab)
    st = _motifs(cfg)
    assert len(st) == len(keys)
    assert st[old]["deprecated"] and st[old]["replaced_by"] == new and not st[new]["deprecated"]
    assert (st[new]["iri"], Namespace("http://purl.org/dc/terms/").replaces, st[old]["iri"]) in _kg(cfg)
    assert "merged" in {v["note"] for v in _staging(cfg, "review_votes.csv") if v["item"] == old}
    res = check.run_check(cfg, vocab)
    assert res["deprecated_motifs"] == 1 and res["accepted_motifs"] == len(keys) - 1
    assert old not in {r["motif_id"] for r in _read(out_file(cfg, "extensions.csv"))}
    assert next(r for r in stages.group_profiles(cfg) if r["motif_id"] == old)["sent_to_llm"] == f"no (deprecated, replaced by {new})"
    assert old not in {(p or {}).get("motif_key") for _, _, p, *_ in stages.plan_motifs(cfg, vocab)}
    assert old not in {r["motif_id"] for r in _read(review.export(cfg, reviewer="dan"))}
    with pytest.raises(SystemExit, match="is not another motif"):
        review.apply(cfg, [_sheet(cfg, "eve", **{new: {"decision": "reject", "replaced_by": "M-9999"}})], vocab)


def test_automatic_flag_reviewed_once(cfg, vocab):
    keys = _accept_all(cfg, vocab)
    risks_path = Path(cfg.path("risks"))
    m0_id = keys[0]
    gone = str(_kg(cfg).value(_motifs(cfg)[m0_id]["iri"], AK.indicatesRisk)).rsplit("/", 1)[-1]
    rows = [r for r in _read(risks_path) if r["nexus_id"] != gone]
    with open(risks_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    assert check.run_check(cfg, vocab)["accepted_motifs_flagged_for_review"] >= 1
    sheet = review.export(cfg, reviewer="bob")
    ch = {r["motif_id"]: r for r in _read(sheet) if r["review_item"] == review.CHANGE}
    assert "risk_missing" in ch[m0_id]["proposed_change"]
    _write(sheet, _read(sheet), **{"*": {"decision": "accept", "review_note": "risk renamed, keep"}})
    res = review.apply(cfg, [sheet], vocab)
    assert res["newly_deprecated"] == [] and not any(m["deprecated"] for m in _motifs(cfg).values())
    check.run_check(cfg, vocab)
    assert not [r for r in _read(review.export(cfg, reviewer="cy")) if r["review_item"] == review.CHANGE]


def test_shacl_ignores_deprecated_motifs(vocab):
    from pyshacl import validate
    from rdflib import Literal
    from rdflib.namespace import OWL, SH, XSD
    risk = "https://w3id.org/airism/risk/r-a"
    motifs = [_motif("live", risk, ["Data", "Model", "Infer", "Data"]), _motif("gone", risk, ["Data", "Model", "Infer", "Data"])]
    g = check.build_graph(vocab, [_profile("w1", "r-a", [])], motifs, {})
    g.add((URIRef(vocab.base + "check/motif/gone"), OWL.deprecated, Literal(True, datatype=XSD.boolean)))
    shapes = Graph().parse(REPO_ROOT / vocab.pcfg["ontology"]["shapes"])
    _, res, _ = validate(g, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    fired = {str(res.value(r, SH.value)).rsplit("/", 1)[-1] for r in res.subjects(RDF.type, SH.ValidationResult)
             if res.value(r, SH.sourceShape) == AK.MotifDetectionShape}
    assert fired == {"live"}


def test_required_task_is_met_by_a_narrower_task(vocab):
    assert "content_generation" in vocab.ancestors["image_generation"]
    risk = "https://w3id.org/airism/risk/r-a"
    motifs = [_motif("perceive", risk, ["Data", "Model", "Infer", "Data"], ["Task=content_generation"])]
    wfs = [_profile("car", "r-a", ["Task=image_generation"]), _profile("bot", "r-a", ["Task=question_answering"])]
    assert [w["incident_id"] for w in check.candidates(vocab, wfs, motifs)["perceive"]] == ["car"]
    assert check.detect(vocab, wfs, motifs, {}) == {"perceive": {"car"}}


def test_new_context_value_needs_a_parent(vocab):
    base = _profile("x", "r-a", [])["answer"]
    new = lambda parent: dict(base, contexts=[{"class": "Task", "existing": "new", "value": "lane keeping", "broader": parent}])
    assert any("needs `broader`" in e for e in check_structure(new(""), vocab, "failure_point"))
    assert any("needs `broader`" in e for e in check_structure(new("healthcare"), vocab, "failure_point"))
    assert check_structure(new("object_detection"), vocab, "failure_point") == []


def test_profile_gives_one_task(vocab):
    a = _profile("x", "r-a", ["Task=object_detection", "Task=navigation"])["answer"]
    assert any("Task values" in e for e in check_structure(a, vocab, "failure_point"))
    assert not check_structure(dict(a, contexts=a["contexts"][:1]), vocab, "failure_point")


def test_superclasses_dropped_before_check(vocab):
    from llm_motif.core import drop_superclasses
    a = _profile("x", "r-a", [])["answer"]
    a["elements"][0].update({"class": "Data", "extra_classes": ["PersonalData", "Image"]})
    drop_superclasses(a, vocab)
    assert (a["elements"][0]["class"], a["elements"][0]["extra_classes"]) == ("PersonalData", ["Image"])
    a["elements"][0].update({"class": "SpecialCategoryPersonalData", "extra_classes": ["PersonalData"]})
    drop_superclasses(a, vocab)
    assert (a["elements"][0]["class"], a["elements"][0]["extra_classes"]) == ("SpecialCategoryPersonalData", [])
    assert not any("superclass" in e for e in check_structure(a, vocab, "failure_point"))


def test_profile_run_tidies_superclasses(cfg, vocab):
    base = FakeMotifProvider()
    answers = []
    for inc in stages.plan_profiles(cfg, vocab):
        d = json.loads(base.complete(inc[2], inc[3], inc[4]).text)
        e = d["elements"][0]
        if vocab.kind_of(e["class"]) == "Data":
            e["extra_classes"] = ["Data"] + (e.get("extra_classes") or [])
        answers.append(json.dumps(d))
    s = stages.run_profiles(cfg, FakeMotifProvider(responses=answers), vocab, log=lambda *_: None)
    assert s.get("skipped", 0) == 0
    rows = [json.loads(l) for l in out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all("Data" not in (e.get("extra_classes") or []) for r in rows for e in r["answer"]["elements"])


def test_profile_run_drops_chains_to_unlisted_risks(cfg, vocab):
    base = FakeMotifProvider()
    answers = []
    for inc in stages.plan_profiles(cfg, vocab):
        d = json.loads(base.complete(inc[2], inc[3], inc[4]).text)
        listed = d["risks"][0]["risk_id"]
        other = next(r for r in inc[1] if r not in {x["risk_id"] for x in d["risks"]})
        d["risk_chain"] = [{"cause": listed, "effect": other, "evidence": "", "rationale": "test"}]
        answers.append(json.dumps(d))
    s = stages.run_profiles(cfg, FakeMotifProvider(responses=answers), vocab, log=lambda *_: None)
    assert s.get("skipped", 0) == 0
    rows = [json.loads(l) for l in out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all(r["answer"]["risk_chain"] == [] for r in rows)
    log = list(csv.DictReader(open(out_file(cfg, "profile_log.csv"), encoding="utf-8")))
    assert all("pipeline dropped risk_chain" in r["issues"] for r in log)


def test_label_lint_flags_loaded_words():
    from llm_motif.core import label_flags
    a = {"elements": [{"id": "m1", "label": "adversarial image"}, {"id": "m2", "label": "camera footage"}]}
    assert label_flags(a) == ["m1 'adversarial image': adversarial"]


def test_new_context_value_reviewed_and_added_under_its_parent(cfg, vocab):
    ps = [_profile(i, "r-toxic", []) for i in ("a1", "a2")]
    for p in ps:
        p["answer"]["contexts"] = [{"class": "Task", "existing": "new", "value": "Lane keeping", "broader": "object_detection",
                                    "rationale": "the car keeps its lane from camera input"}]
    _write_profiles(cfg, ps)
    sheet = review.export(cfg, reviewer="ann")
    rows = [r for r in _read(sheet) if r["review_item"] == review.NEWCTX]
    assert [(r["context_value"], r["linked_to"], r["based_on_incidents"]) for r in rows] == [("Task=Lane keeping", "object_detection", "a1 a2")]
    _write(sheet, _read(sheet), **{"": {"decision": "accept", "linked_to": "content_generation"}})
    assert review.apply(cfg, [sheet], vocab)["new_context_values"] == 1
    from rdflib.namespace import SKOS
    (value, parent), = list(_kg(cfg).subject_objects(SKOS.broader))
    assert str(value).endswith("/context/task/lane-keeping") and parent == AK.content_generation
    assert (value, RDF.type, AK.Task) in _kg(cfg)
    assert not [r for r in _read(review.export(cfg, reviewer="bob")) if r["review_item"] == review.NEWCTX]
    _write(sheet, _read(sheet), **{"": {"decision": "accept", "linked_to": "healthcare"}})
    with pytest.raises(SystemExit, match="is not an existing Task value"):
        review.apply(cfg, [sheet], vocab)


def test_accepted_motif_brings_its_incident_systems_as_evidence(cfg, vocab):
    keys = _accept_all(cfg, vocab)
    from rdflib.namespace import PROV
    g = _kg(cfg)
    systems = set(g.subjects(RDF.type, AK.AISystem))
    assert systems and {str(m).rsplit("/", 1)[-1] for m, _ in g.subject_objects(PROV.wasDerivedFrom)} == set(keys)
    assert all(g.value(s, AK.source) and "not a verified architecture" in str(g.value(s, AK.description)) for s in systems)
    wf = next(g.subjects(RDF.type, AK.AIWorkflow))
    arch = g.value(wf, AK.hasArchitecturalContext)
    assert list(g.objects(arch, AK.hasElement)) and (None, AK.uses, None) in g
    stored = (Path(cfg.path("accepted_dir")) / "motif_versions.jsonl").read_text(encoding="utf-8")
    assert '"evidence": "' not in stored
    g = Graph().parse(check.export_systems(cfg, vocab))
    assert len(set(g.subjects(RDF.type, AK.AIWorkflow))) == len(stages.read_jsonl(out_file(cfg, "profiles.jsonl")))


def test_covered_by_marks_narrower_same_risk_motifs_only():
    from llm_motif.check import covered_by
    motifs = [{"motif_key": k, "answer": {"risk_id": r}} for k, r in
              [("gen", "r-a"), ("spec", "r-a"), ("other", "r-b"), ("dupa", "r-c"), ("dupb", "r-c")]]
    on_templates = {"gen": {"gen", "spec"}, "spec": {"spec"}, "other": {"other", "spec"},
                    "dupa": {"dupa", "dupb"}, "dupb": {"dupa", "dupb"}}
    assert covered_by(motifs, on_templates) == {"spec": ["gen"], "dupb": ["dupa"]}


def test_same_template_flag_needs_mutual_match_and_crosswalk_link():
    from llm_motif.check import same_template_linked
    motifs = [{"motif_key": k, "answer": {"risk_id": r}} for k, r in
              [("m1", "ibm-jb"), ("m2", "owasp-01"), ("m3", "mit-x"), ("m4", "ibm-jb2")]]
    on_templates = {"m1": {"m1", "m2", "m3", "m4"}, "m2": {"m1", "m2"}, "m3": {"m1", "m3"}, "m4": {"m4"}}
    links = {frozenset(("ibm-jb", "owasp-01")): "ibm-jb relatedMatch owasp-01",
             frozenset(("ibm-jb", "ibm-jb2")): "ibm-jb broadMatch ibm-jb2"}
    out = same_template_linked(motifs, on_templates, links)
    assert out == {"m1": [("m2", "ibm-jb relatedMatch owasp-01")], "m2": [("m1", "ibm-jb relatedMatch owasp-01")]}


def _read(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def _write(path, rows, **changes):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({**r, **changes.get(r["motif_id"], changes.get("*", {}))})


def _staging(cfg, name):
    return _read(Path(cfg.path("accepted_dir")) / name)


def _kg(cfg):
    p = Path(cfg.path("accepted_dir")) / "accepted_motifs.ttl"
    return Graph().parse(p) if p.exists() else Graph()


def _motifs(cfg):
    from rdflib.namespace import DCTERMS, OWL, PROV, RDFS
    g, out = _kg(cfg), {}
    for m in g.subjects(RDF.type, AK.RiskMotif):
        rep = g.value(m, DCTERMS.isReplacedBy)
        arch = next(a for a in g.objects(m, AK.requiresContext) if (a, RDF.type, AK.ArchitecturalContext) in g)
        out[str(g.value(m, AK.identifier))] = {
            "iri": m, "deprecated": (m, OWL.deprecated, None) in g,
            "deprecated_at": str(g.value(m, PROV.invalidatedAtTime) or ""),
            "replaced_by": str(rep).rsplit("/", 1)[-1] if rep else "",
            "located": sorted(str(e).rsplit("/", 1)[-1] for e in g.objects(m, AK.manifestsAt)),
            "sources": {str(s) for s in g.objects(m, AK.source)},
            "elements": len(list(g.objects(arch, AK.hasElement))),
            "comment": str(g.value(m, RDFS.comment) or "")}
    return out


def _reviewers(cfg, motif_id):
    return {v["reviewer"] for v in _staging(cfg, "review_votes.csv") if v["item"] == motif_id and v["decision"] == "accept"}


def test_apply_keeps_accepted_motifs_and_adds_new_ones(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    rows = _read(review.export(cfg, reviewer="ann"))
    assert len(rows) >= 2 and all(r["review_item"] == review.NEW and r["reviewer"] == "ann" for r in rows)
    first = rows[0]["motif_id"]
    sheet_ann = out_file(cfg, "review_sheet_ann.csv")
    _write(sheet_ann, rows, **{first: {"decision": "accept"}})
    assert review.apply(cfg, [sheet_ann], vocab)["newly_accepted"] == [first]
    bob = _read(review.export(cfg, reviewer="bob"))
    assert first not in {r["motif_id"] for r in bob}
    sheet_bob = out_file(cfg, "review_sheet_bob.csv")
    _write(sheet_bob, bob, **{"*": {"decision": "accept"}})
    res = review.apply(cfg, [sheet_ann, sheet_bob], vocab)
    assert sorted(res["newly_accepted"]) == sorted(r["motif_id"] for r in bob)
    assert len(_motifs(cfg)) == len(rows) and _reviewers(cfg, first) == {"ann"}
    assert len(_staging(cfg, "review_votes.csv")) == len(rows)


def test_new_incident_matching_an_accepted_motif_extends_it(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    sheet = review.export(cfg)
    rows = _read(sheet)
    _write(sheet, rows, **{"*": {"decision": "accept", "reviewer": "ann"}})
    review.apply(cfg, sheet, vocab)
    n_elements = sum(m["elements"] for m in _motifs(cfg).values())
    out = Path(cfg.path("output_dir"))
    profiles = stages.read_jsonl(out_file(cfg, "profiles.jsonl"))
    new = dict(profiles[0], incident_id="aiid-9", title="New incident", url="https://incidentdatabase.ai/cite/9/")
    (out_file(cfg, "profiles.jsonl")).write_text("".join(json.dumps(p) + "\n" for p in profiles + [new]), encoding="utf-8")
    res = check.run_check(cfg, vocab)
    assert res["accepted_motifs"] == len(rows) and res["motifs"] == 0
    ext = _read(review.export(cfg, reviewer="bob"))
    assert ext and all(r["review_item"] == review.EXTEND for r in ext)
    assert {r["motif_id"] for r in ext if r["based_on_incidents"] == "aiid-9"} == {r["motif_id"] for r in rows}
    sheet_bob = out_file(cfg, "review_sheet_bob.csv")
    with open(sheet_bob, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ext[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({**r, "decision": "accept" if r["based_on_incidents"] == "aiid-9" else "reject"} for r in ext)
    n_other = sum(1 for r in ext if r["based_on_incidents"] != "aiid-9")
    res = review.apply(cfg, [sheet_bob], vocab)
    assert res["accepted"] == len(rows) and res["rejected"] == n_other and res["newly_accepted"] == []
    assert all(any(s.endswith("/cite/9/") for s in m["sources"]) for m in _motifs(cfg).values())
    assert {v["reviewer"] for v in _staging(cfg, "review_votes.csv") if v["kind"] == "source" and v["decision"] == "accept"} == {"bob"}
    assert sum(m["elements"] for m in _motifs(cfg).values()) == n_elements
    assert check.run_check(cfg, vocab)["extension_candidates"] == 0


def test_rejected_motif_hidden_until_its_group_has_a_new_incident(cfg, vocab):
    cfg["group"].update({"min_support": 2})
    _write_profiles(cfg, [_profile("a1", "r-toxic", []), _profile("a2", "r-toxic", [])])
    gid = next(r["motif_id"] for r in stages.group_profiles(cfg) if r["motif_level"] == stages.ARCH)
    stages.run_motifs(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    out = Path(cfg.path("output_dir"))
    sheet = out_file(cfg, "review_sheet_ann.csv")
    _write(sheet, _read(review.export(cfg, reviewer="ann")), **{gid: {"decision": "reject", "review_note": "R4 too general"}})
    assert review.apply(cfg, [sheet], vocab)["rejected"] == 1
    vote = next(v for v in _staging(cfg, "review_votes.csv") if v["item"] == gid)
    assert (vote["decision"], vote["evidence"], vote["note"]) == ("reject", "a1 a2", "R4 too general")
    row = next(r for r in stages.group_profiles(cfg) if r["motif_id"] == gid)
    assert row["sent_to_llm"].startswith("no (rejected before")
    assert gid not in {r["motif_id"] for r in _read(review.export(cfg, reviewer="bob", force=True))}
    _write_profiles(cfg, [_profile(i, "r-toxic", []) for i in ("a1", "a2", "a3")])
    assert next(r for r in stages.group_profiles(cfg) if r["motif_id"] == gid)["sent_to_llm"] == "yes"
    stages.run_motifs(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    again = next(r for r in _read(review.export(cfg, reviewer="bob", force=True)) if r["motif_id"] == gid)
    assert "rejected by ann" in again["previously_rejected"] and "(R4 too general)" in again["previously_rejected"]
    assert "open again" in again["previously_rejected"]


def test_accepted_general_motif_not_abstracted_again_but_parent_of_specific(cfg, vocab):
    cfg["group"].update({"min_support": 2, "application_min_support": 3})
    _write_profiles(cfg, [_profile("a1", "r-toxic", ["Domain=healthcare"]), _profile("a2", "r-toxic", ["Domain=healthcare"]),
                          _profile("a3", "r-toxic", []), _profile("a4", "r-bias", ["Domain=healthcare"])])
    rows = stages.group_profiles(cfg)
    gen = next(r for r in rows if r["motif_level"] == stages.ARCH and r["top_risk"] == "r-toxic")
    stages.run_motifs(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    sheet = out_file(cfg, "review_sheet_ann.csv")
    _write(sheet, _read(review.export(cfg, reviewer="ann")), **{gen["motif_id"]: {"decision": "accept"}})
    assert review.apply(cfg, [sheet], vocab)["newly_accepted"] == [gen["motif_id"]]
    rows = {r["motif_id"] or r["motif_hash"]: r for r in stages.group_profiles(cfg)}
    assert rows[gen["motif_id"]]["sent_to_llm"] == "no (already accepted)"
    planned = list(stages.plan_motifs(cfg, vocab))
    assert gen["motif_id"] not in {g["motif_id"] for g, *_ in planned}
    spec = [(g, parent) for g, _, parent, *_ in planned if g["motif_level"] == stages.APP]
    assert spec and all(p and p.get("accepted") and p["motif_key"] == gen["motif_id"] for _, p in spec)


def test_extension_only_for_incidents_profiled_after_acceptance(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    sheet = review.export(cfg)
    _write(sheet, _read(sheet), **{"*": {"decision": "accept", "reviewer": "ann"}})
    review.apply(cfg, sheet, vocab)
    from rdflib.namespace import DCTERMS
    assert all(_kg(cfg).value(m["iri"], DCTERMS.dateAccepted) for m in _motifs(cfg).values())
    ledger = {r["incident_id"]: r["first_profiled"] for r in _staging(cfg, "profiled_incidents.csv")}
    out = Path(cfg.path("output_dir"))
    profiles = stages.read_jsonl(out_file(cfg, "profiles.jsonl"))
    assert set(ledger) == {p["incident_id"] for p in profiles}
    new = dict(profiles[0], incident_id="aiid-9", title="New", url="https://incidentdatabase.ai/cite/9/")
    (out_file(cfg, "profiles.jsonl")).write_text("".join(json.dumps(p) + "\n" for p in profiles + [new]), encoding="utf-8")
    acc_mod = __import__("llm_motif.accepted", fromlist=["update_ledger"])
    led_path = Path(cfg.path("accepted_dir")) / "profiled_incidents.csv"
    rows = _read(led_path) + [{"incident_id": "aiid-9", "first_profiled": "2999-01-01T00:00:00"}]
    with open(led_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["incident_id", "first_profiled"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    res = check.run_check(cfg, vocab)
    ext = _read(out_file(cfg, "extensions.csv"))
    assert ext and {e["incident_id"] for e in ext} == {"aiid-9"}
    assert acc_mod.update_ledger(cfg, ["aiid-9"]) == 0
    assert res["extension_candidates"] == len(ext)


def test_contested_items_wait_for_the_adjudicator(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    out = Path(cfg.path("output_dir"))
    keys = [r["motif_id"] for r in _read(review.export(cfg, reviewer="ann"))]
    assert len(keys) >= 2
    first, second = keys[0], keys[1]
    _write(out_file(cfg, "review_sheet_ann.csv"), _read(review.export(cfg, reviewer="ann", force=True)),
           **{"*": {"decision": "accept"}})
    _write(out_file(cfg, "review_sheet_bob.csv"), _read(review.export(cfg, reviewer="bob")),
           **{"*": {"decision": "accept"}, first: {"decision": "reject", "review_note": "too general"}})
    sheets = [out_file(cfg, "review_sheet_ann.csv"), out_file(cfg, "review_sheet_bob.csv")]
    st = review.status(cfg, sheets)
    assert st["contested"] == 1 and st["reject"] == 0 and st["accept"] == len(keys) - 1
    assert st["fleiss_kappa"] is not None and st["rejects_without_note"] == 0
    assert not (Path(cfg.path("accepted_dir")) / "review_votes.csv").exists()
    adj = _read(review.adjudication_path(cfg))
    assert [r["motif_id"] for r in adj] == [first] and "bob: too general" in adj[0]["review_notes"]
    res = review.apply(cfg, sheets, vocab)
    assert res["contested"] == 1 and res["adjudication_waiting"] == 1
    accepted = set(_motifs(cfg))
    assert first not in accepted and second in accepted
    _write(review.adjudication_path(cfg), adj, **{first: {"adjudicator": "cy", "final_decision": "accept",
                                                        "adjudication_note": "fits all incidents"}})
    review.status(cfg, sheets)
    assert _read(review.adjudication_path(cfg))[0]["final_decision"] == "accept"
    res = review.apply(cfg, sheets, vocab)
    assert res["decided_by_adjudication"] == 1 and res["newly_accepted"] == [first]
    assert first in _motifs(cfg)
    adj_votes = [v for v in _staging(cfg, "review_votes.csv") if v["item"] == first and v["role"] == "adjudicator"]
    assert [(v["reviewer"], v["decision"]) for v in adj_votes] == [("cy", "accept")]
    from rdflib.namespace import PROV
    g, ms = _kg(cfg), _motifs(cfg)
    names = lambda k, p: {str(n) for n in g.objects(ms[k]["iri"], p)}
    assert names(first, AK.reviewedBy) == {"ann"} and names(first, AK.adjudicatedBy) == {"cy"}
    assert names(second, AK.reviewedBy) == {"ann", "bob"} and not names(second, AK.adjudicatedBy)
    assert not list(g.triples((None, PROV.wasGeneratedBy, None)))
    with pytest.raises(SystemExit, match="without an adjudicator"):
        _write(review.adjudication_path(cfg), adj, **{first: {"final_decision": "reject"}})
        review.apply(cfg, sheets, vocab)


def test_quorum_keeps_items_pending(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    cfg["review"] = {"min_reviewers": 2, "threshold": "2/3"}
    out = Path(cfg.path("output_dir"))
    _write(out_file(cfg, "review_sheet_ann.csv"), _read(review.export(cfg, reviewer="ann")), **{"*": {"decision": "accept"}})
    res = review.apply(cfg, [out_file(cfg, "review_sheet_ann.csv")], vocab)
    assert res["pending"] == res["rows_decided"] and res["motifs_in_kg"] == 0
    _write(out_file(cfg, "review_sheet_bob.csv"), _read(review.export(cfg, reviewer="bob")), **{"*": {"decision": "accept"}})
    res = review.apply(cfg, [out_file(cfg, "review_sheet_bob.csv")], vocab)
    assert res["motifs_in_kg"] == res["rows_decided"] and res["pending"] == 0
    cfg["review"] = {"threshold": "1/2"}
    with pytest.raises(SystemExit, match="threshold"):
        review.apply(cfg, [out_file(cfg, "review_sheet_bob.csv")], vocab)


def test_readable_ids_are_stable_and_plain_numbers_for_every_level(cfg):
    cfg["group"].update({"min_support": 2, "application_min_support": 2})
    _write_profiles(cfg, [_profile("a1", "r-a", ["Domain=healthcare"]),
                          _profile("a2", "r-a", []), _profile("a3", "r-a", ["Domain=healthcare"]),
                          _profile("a4", "r-b", ["Domain=healthcare"])])
    rows = {(r["motif_level"], r["shared_context"] or r["top_risk"]): r for r in stages.group_profiles(cfg)}
    gen, spec = rows[(stages.ARCH, "r-a")], rows[(stages.APP, "Domain=healthcare")]
    assert gen["motif_id"] == "M-0001" and spec["motif_id"] == "M-0002"
    assert spec["architectural_motif_id"] == "M-0001"
    assert rows[(stages.ARCH, "r-b")]["motif_id"] == ""
    _write_profiles(cfg, [_profile("a1", "r-a", ["Domain=healthcare"]), _profile("a2", "r-a", []),
                          _profile("a3", "r-a", ["Domain=healthcare"]),
                          _profile("a4", "r-b", ["Domain=healthcare"]), _profile("a5", "r-b", [])])
    again = {(r["motif_level"], r["shared_context"] or r["top_risk"]): r["motif_id"] for r in stages.group_profiles(cfg)}
    assert again[(stages.ARCH, "r-a")] == "M-0001" and again[(stages.APP, "Domain=healthcare")] == "M-0002"
    assert again[(stages.ARCH, "r-b")] == "M-0003"


def test_architecture_text_shows_roles_flow_and_risk_location():
    from llm_motif.core import structure_text
    a = {"elements": [{"id": "m1", "class": "Data", "label": "user prompt"}, {"id": "m2", "class": "LLM", "label": "chat model"},
                      {"id": "m3", "class": "Infer", "label": "answer generation"},
                      {"id": "m4", "class": "Data", "label": "answer"}, {"id": "m5", "class": "Data"}],
         "flows": [{"from": "m3", "relation": "uses", "to": "m1"}, {"from": "m3", "relation": "uses", "to": "m2"},
                   {"from": "m3", "relation": "produces", "to": "m4"}], "manifests_at": ["m4"]}
    assert structure_text(a) == ("user prompt (Data) + chat model (LLM) -> [answer generation (Infer)] -> "
                                 "answer (Data) [!]; Data")
    assert "[!]" not in structure_text(a, mark=False)
    a["manifests_at"] = ["m1", "m4"]
    assert structure_text(a).startswith("user prompt (Data) [!] + chat model (LLM) -> ") and "answer (Data) [!]" in structure_text(a)


def test_motif_located_at_several_elements_and_reviewer_can_correct_it(cfg, vocab):
    from llm_motif.core import check_structure
    run_all(cfg, vocab)
    out = Path(cfg.path("output_dir"))
    motifs = stages.read_jsonl(out_file(cfg, "motifs.jsonl"))
    m = motifs[0]
    assert check_structure(dict(m["answer"], manifests_at=["m1", "m9"]), vocab, "manifests_at")
    m["answer"]["manifests_at"] = ["m1", "m4"]
    (out_file(cfg, "motifs.jsonl")).write_text("".join(json.dumps(x) + "\n" for x in motifs), encoding="utf-8")
    check.run_check(cfg, vocab)
    rows = _read(review.export(cfg, reviewer="ann"))
    row = next(r for r in rows if r["motif_id"] == m["motif_key"])
    assert row["risk_located_at_ids"] == "m1 m4" and row["risk_appears_at"].count(";") == 1
    sheet = out_file(cfg, "review_sheet_ann.csv")
    _write(sheet, rows, **{m["motif_key"]: {"decision": "accept", "risk_located_at_ids": "m3 m4"}})
    review.apply(cfg, [sheet], vocab)
    assert _motifs(cfg)[m["motif_key"]]["located"] == ["m3", "m4"]
    acc = {x["motif_key"]: x for x in __import__("llm_motif.accepted", fromlist=["load"]).load(cfg, vocab, {})}
    assert acc[m["motif_key"]]["answer"]["manifests_at"] == ["m3", "m4"]


def test_motifs_with_the_old_single_location_still_work():
    from llm_motif.core import located_at
    assert located_at({"manifest_condition": "m4"}) == ["m4"]
    assert located_at({"manifests_at": ["m1", "m4"], "manifest_condition": "m4"}) == ["m1", "m4"]
    assert located_at({"failure_point": "e2"}) == ["e2"] and located_at({}) == []


def test_reviewer_correction_of_risk_location_is_checked(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    out = Path(cfg.path("output_dir"))
    rows = _read(review.export(cfg, reviewer="ann"))
    key = rows[0]["motif_id"]
    _write(out_file(cfg, "review_sheet_ann.csv"), rows, **{key: {"decision": "accept", "risk_located_at_ids": "m9"}})
    with pytest.raises(SystemExit, match="must be element ids of the motif"):
        review.apply(cfg, [out_file(cfg, "review_sheet_ann.csv")], vocab)
    llm = rows[0]["risk_located_at_ids"].split()
    located = lambda: _motifs(cfg)[key]["located"]
    bob, cy = _read(review.export(cfg, reviewer="bob")), _read(review.export(cfg, reviewer="cy"))
    _write(out_file(cfg, "review_sheet_ann.csv"), rows, **{key: {"decision": "accept", "risk_located_at_ids": "m1"}})
    _write(out_file(cfg, "review_sheet_bob.csv"), bob, **{key: {"decision": "accept", "risk_located_at_ids": "m3"}})
    review.apply(cfg, [out_file(cfg, "review_sheet_ann.csv"), out_file(cfg, "review_sheet_bob.csv")], vocab)
    assert located() == sorted(llm)
    _write(out_file(cfg, "review_sheet_cy.csv"), cy, **{key: {"decision": "accept", "risk_located_at_ids": "m3"}})
    review.apply(cfg, [out_file(cfg, "review_sheet_cy.csv")], vocab)
    assert located() == ["m3"]


def test_agent_participates_in_process(vocab):
    from llm_motif.core import structure_text
    a = {"elements": [{"id": "m1", "class": "Data", "label": "recommendation"}, {"id": "m2", "class": "Agent", "label": "clinician"},
                      {"id": "m3", "class": "Infer", "label": "approval"}, {"id": "m4", "class": "Data", "label": "decision"}],
         "flows": [{"from": "m3", "relation": "uses", "to": "m1"}, {"from": "m2", "relation": "participatedIn", "to": "m3"},
                   {"from": "m3", "relation": "produces", "to": "m4"}], "contexts": [], "manifests_at": ["m4"]}
    assert check_structure(a, vocab, "manifests_at") == []
    assert structure_text(a) == "recommendation (Data) -> [approval (Infer) with clinician (Agent)] -> decision (Data) [!]"
    a["flows"].append({"from": "m1", "relation": "participatedIn", "to": "m2"})
    errs = check_structure(a, vocab, "manifests_at")
    assert any("cannot be the subject of participatedIn" in e for e in errs)
    assert any("cannot be the object of participatedIn" in e for e in errs)


def test_motif_with_agent_detected_only_when_agent_takes_part():
    from pyshacl import validate
    onto = REPO_ROOT / "ontology" / "new_design"
    base = Graph().parse(onto / "airkg.ttl")
    shapes = Graph().parse(onto / "shapes.ttl")
    ttl = """@prefix : <https://w3id.org/airism#> .
    :r a :Risk . :m a :RiskMotif ; :indicatesRisk :r ; :requiresContext :ma ; :manifestsAt :md .
    :ma a :ArchitecturalContext ; :hasElement :mrec , :mhum , :mapp , :md .
    :mrec a :Data . :mhum a :Agent . :mapp a :Infer ; :uses :mrec ; :produces :md . :md a :Data . :mhum :participatedIn :mapp .
    :sys a :AISystem ; :hasWorkflow :wf . :wf a :AIWorkflow ; :isWorkflowOf :sys ; :hasArchitecturalContext :wa .
    :wa a :ArchitecturalContext ; :hasElement :rec , :doc , :app , :dec .
    :rec a :Data . :doc a :Agent . :app a :Infer ; :uses :rec ; :produces :dec . :dec a :Data .
    """

    def matches(extra: str) -> bool:
        g = Graph()
        for t in base:
            g.add(t)
        g.parse(data=ttl + extra, format="turtle")
        _, res, _ = validate(g, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
        return (None, URIRef("http://www.w3.org/ns/shacl#focusNode"), AK.wf) in res

    assert not matches("")
    assert matches(":doc :participatedIn :app .")


def test_split_holds_out_labelled_aiid_incidents_only(cfg, monkeypatch):
    from llm_motif import evaluate
    cfg["evaluation"] = {"test_fraction": 0.5, "seed": "s"}
    incs = [{"incident_id": f"aiid-{i}", "source": "aiid", "mit_risk_ids": "r-toxic"} for i in range(400)]
    test = [i["incident_id"] for i in incs if evaluate.is_test(cfg, i)]
    assert 150 < len(test) < 250 and test == [i["incident_id"] for i in incs if evaluate.is_test(cfg, i)]
    assert not any(evaluate.is_test(cfg, dict(i, source="avid")) for i in incs)
    assert not any(evaluate.is_test(cfg, dict(i, mit_risk_ids="")) for i in incs)
    monkeypatch.setattr(stages, "test_ids", lambda c: set(test))
    cfg["group"].update({"min_support": 1})
    ids = [i["incident_id"] for i in incs[:40]]
    _write_profiles(cfg, [_profile(i, "r-a", []) for i in ids])
    grouped = {i for r in stages.group_profiles(cfg) for i in r["incidents"].split()}
    assert grouped == {i for i in ids if i not in test}


def test_shortlist_gives_no_mit_labels_to_test_incidents(cfg):
    from llm_motif.evaluate import is_test
    cfg["evaluation"] = {"test_fraction": 0.5, "seed": "s"}
    incs = [{"incident_id": f"aiid-{i}", "source": "aiid", "title": "x", "description": "nothing in common",
             "mit_risk_ids": "r-toxic"} for i in range(20)]
    sl = stages.build_risk_shortlist(cfg, incs, stages.load_risks(cfg))
    for inc in incs:
        assert ("r-toxic" in sl[inc["incident_id"]]) == (not is_test(cfg, inc))


def test_mit_targets_follow_crosswalk_levels(cfg):
    from llm_motif.evaluate import mit_targets
    mit = {"mit-1.1": "1", "mit-1.2": "1", "mit-2.1": "2"}
    cw = [{"subject_nexus_id": "ibm-a", "predicate": "exactMatch", "object_nexus_id": "owasp-a"},
          {"subject_nexus_id": "owasp-a", "predicate": "closeMatch", "object_nexus_id": "mit-1.1"},
          {"subject_nexus_id": "ibm-b", "predicate": "broadMatch", "object_nexus_id": "mit-2.1"},
          {"subject_nexus_id": "ibm-c", "predicate": "relatedMatch", "object_nexus_id": "mit-1.2"}]
    of = mit_targets(cfg, cw, mit)
    assert of("mit-1.2") == ({"mit-1.2"}, {"1"})
    assert of("ibm-a") == ({"mit-1.1"}, {"1"})
    assert of("ibm-b") == (set(), {"2"})
    assert of("ibm-c") == (set(), set())


def test_evaluate_scores_detections_on_test_incidents(cfg, vocab, monkeypatch):
    from llm_motif import evaluate
    cfg["evaluation"] = {"test_fraction": 0.5, "seed": "s"}
    monkeypatch.setattr(evaluate, "test_ids", lambda c: {"aiid-1"})
    _write_profiles(cfg, [_profile("aiid-1", "r-toxic", []), _profile("aiid-2", "r-toxic", [])])
    motif = {"motif_key": "M-0001", "answer": dict(_motif("M-0001", "", ["Data", "Model", "Infer", "Data"])["answer"],
                                                  risk_id="r-toxic", risk_iri="", support=["aiid-9"])}
    out_file(cfg, "motifs.jsonl").write_text(json.dumps(motif) + "\n", encoding="utf-8")
    s = evaluate.run_evaluate(cfg, vocab)
    assert s["test_incidents_with_mit_labels"] == 1 and s["test_incidents_profiled"] == 1
    assert s["precision_strict"] == "1.000" and s["recall_strict"] == "1.000"
    assert s["motifs_built_from_test_incidents"] == []
    assert s["by_subset"]["aiid-gmf"]["precision_strict"] == "1.000"


def test_detect_stops_after_enough_matches(vocab, monkeypatch):
    monkeypatch.setattr(check, "CHUNK", 1)
    monkeypatch.setattr(check, "_structure_key", lambda v, a: id(a))
    risk = "https://w3id.org/airism/risk/r-a"
    wfs = [_profile(f"nn{i}", "r-a", []) for i in range(10)]
    motif = _motif("M-1", risk, ["Data", "Model", "Infer", "Data"])
    assert len(check.detect(vocab, wfs, [motif], {})["M-1"]) == 10
    assert 3 < len(check.detect(vocab, wfs, [motif], {}, stop_after=3)["M-1"]) <= 10
    assert len(check.detect(vocab, wfs[:3], [motif], {}, stop_after=1)["M-1"]) == 2


def test_model_per_stage(cfg):
    from llm_motif.core import stage_cfg
    cfg["model"] = {"profile": "claude-haiku-5-5", "abstract": "claude-sonnet-5-5", "judge": None}
    with pytest.raises(SystemExit, match="model.judge"):
        stage_cfg(cfg, "judge")
    assert stage_cfg(cfg, "profile")["model"] == "claude-haiku-5-5"
    assert stage_cfg(cfg, "abstract")["model"] == "claude-sonnet-5-5"
    cfg["model"] = "claude-opus-5-5"
    assert stage_cfg(cfg, "profile")["model"] == stage_cfg(cfg, "abstract")["model"] == "claude-opus-5-5"


def test_per_source_takes_gmf_and_nogmf_subsets(cfg):
    cfg["scope"].update({"per_source": {"aiid-gmf": 1, "aiid-nogmf": 1}, "sample": "first"})
    incs = stages.load_incidents(cfg)
    assert [i["incident_id"] for i in incs] == ["aiid-1", "aiid-3"]
    assert [stages.subset_of(i) for i in incs] == ["aiid-gmf", "aiid-nogmf"]
    cfg["scope"]["per_source"] = {"aiid": 5}
    assert [i["incident_id"] for i in stages.load_incidents(cfg)] == ["aiid-1", "aiid-2"]


def test_random_sample_is_seeded(cfg):
    cfg["scope"].update({"per_source": {"aiid": 1}, "sample": "random", "sample_seed": "s"})
    first = [i["incident_id"] for i in stages.load_incidents(cfg)]
    assert len(first) == 1 and first == [i["incident_id"] for i in stages.load_incidents(cfg)]
    picks = set()
    for seed in "abcdefgh":
        cfg["scope"]["sample_seed"] = seed
        picks |= {i["incident_id"] for i in stages.load_incidents(cfg)}
    assert picks == {"aiid-1", "aiid-2"}


def test_groups_and_profiles_record_the_subset(cfg, vocab):
    stages.run_profiles(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    assert {p["subset"] for p in stages.read_jsonl(out_file(cfg, "profiles.jsonl"))} == {"aiid-gmf"}
    rows = stages.group_profiles(cfg)
    assert rows and all(r["incidents_by_subset"] == f"aiid-gmf {r['number_of_incidents']}" for r in rows)


def test_profile_gives_at_most_one_domain(vocab):
    one = _profile("x", "r-a", ["Domain=education", "Task=content_generation"])["answer"]
    assert check_structure(one, vocab, "failure_point") == []
    two = _profile("x", "r-a", ["Domain=education", "Domain=manufacturing", "Task=content_generation"])["answer"]
    assert any("Domain values" in e for e in check_structure(two, vocab, "failure_point"))
    assert not any("Domain" in e for e in check_structure(two, vocab, "manifests_at"))


def test_schema_offers_no_new_terms(cfg, vocab):
    schema = next(stages.plan_profiles(cfg, vocab, limit=1))[4]
    ctx = schema["properties"]["contexts"]["items"]["properties"]
    assert "new" not in ctx["existing"]["enum"] and "broader" not in ctx


def test_motif_validation_marks_generic_and_weak_group_match(cfg):
    cfg["motif_checks"] = {"max_match_share": 0.3, "min_group_matched": 0.5}
    train = {f"s{i}" for i in range(10)}
    m = {"answer": {"support": ["s0", "s1"]}, "shown_incident_ids": ["s0", "s1", "s2"]}
    generic = check.validation(cfg, m, train, train)
    assert generic["too_generic"] == "yes" and generic["motif_validation"] == "fail"
    ok = check.validation(cfg, m, {"s0", "s1"}, train)
    assert ok["match_share"] == "0.200" and ok["matches_shown_systems"] == "2 of 3" and ok["motif_validation"] == "pass"
    weak = check.validation(cfg, m, {"s0"}, train)
    assert weak["fits_group"] == "no" and weak["too_generic"] == "no" and weak["motif_validation"] == "fail"


def test_abstraction_keeps_candidates_that_fail_motif_validation(cfg, vocab):
    cfg["motif_checks"] = {"max_match_share": 0.3, "min_group_matched": 0.5}
    _, _, s2 = run_all(cfg, vocab)
    assert s2["motifs"] >= 1 and s2.get("skipped", 0) == 0
    res = check.run_check(cfg, vocab)
    rows = _read(out_file(cfg, "check.csv"))
    assert res["too_generic"] == len(rows) and all(r["motif_validation"] == "fail" for r in rows)
    assert all(m["shown_incident_ids"] for m in stages.read_jsonl(out_file(cfg, "motifs.jsonl")))


def test_shown_systems_are_a_seeded_sample():
    profiles = {f"a{i}": {"incident_id": f"a{i}"} for i in range(30)}
    g = {"motif_hash": "m1", "incidents": " ".join(sorted(profiles))}
    pick = lambda seed: [p["incident_id"] for p in stages.shown_systems(
        {"group": {"max_profiles_per_call": 8, "sample_seed": seed}}, g, profiles)]
    assert pick(None) == sorted(profiles)[:8]
    assert pick("s") == pick("s") and len(pick("s")) == 8 and pick("s") != pick(None)


def test_run_stops_when_the_provider_fails(cfg, vocab):
    from llm_mitigation.providers import ProviderError
    assert stages.provider_down("API error 402: budget exceeded") and stages.provider_down("connection error: x")
    assert not stages.provider_down("API error 400: bad request") and not stages.provider_down("answer truncated at max_tokens")

    class Broke(FakeMotifProvider):
        def complete(self, system, user, schema):
            raise ProviderError("API error 402: budget exceeded")
    with pytest.raises(SystemExit, match="provider failed"):
        stages.run_profiles(cfg, Broke(), vocab, log=lambda *_: None)


def _judgement(parts, **verdicts):
    return {k: [{"id": i, "verdict": verdicts.get(i, "supported"), "rationale": "r", "quote": ""} for i, _ in v]
            for k, v in parts.items()}


def test_system_judge_excludes_or_prunes():
    a = _profile("x", "r-a", ["Task=content_generation", "Domain=education"])["answer"]
    a["risks"].append({"risk_id": "r-b", "confidence": "medium", "rationale": "x"})
    a["risk_chain"] = [{"cause": "r-a", "effect": "r-b"}]
    parts = judge.system_parts(a)
    assert [i for i, _ in parts["flows"]] == ["f1", "f2", "f3"] and [i for i, _ in parts["contexts"]] == ["c1", "c2"]
    assert judge.system_decision(a, _judgement(parts)) == (a, [], [])
    assert judge.system_decision(a, _judgement(parts, e2="not_supported"))[0] is None
    assert judge.system_decision(a, _judgement(parts, f1="not_supported"))[0] is None
    out, why, _ = judge.system_decision(a, _judgement(parts, **{"r-a": "not_supported"}))
    assert out is None and why == ["main risk r-a"]
    out, removed, flagged = judge.system_decision(a, _judgement(
        parts, c2="not_supported", failure_point="not_supported", e1="unclear", **{"r-b": "not_supported"}))
    assert [c["existing"] for c in out["contexts"]] == ["content_generation"] and out["failure_point"] == ""
    assert [r["risk_id"] for r in out["risks"]] == ["r-a"] and out["risk_chain"] == []
    assert removed == ["context Domain=education", "risk r-b", "failure point e4"] and flagged == ["element e1"]
    out, removed, flagged = judge.system_decision(a, _judgement(
        parts, c2="unclear", failure_point="unclear", f1="unclear", **{"r-a": "unclear", "r-b": "unclear"}))
    assert removed == ["context Domain=education", "risk r-b", "failure point e4"]
    assert [r["risk_id"] for r in out["risks"]] == ["r-a"] and flagged == ["flow f1", "main risk r-a"]
    assert any("exactly once" in e for e in judge.parts_check(parts)({k: [] for k in parts}))


def test_grouping_uses_only_systems_kept_by_the_judge(cfg, vocab):
    cfg["judge"]["systems"] = True
    stages.run_profiles(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    with pytest.raises(SystemExit, match="judge-systems"):
        stages.group_profiles(cfg)
    systems = stages.read_jsonl(out_file(cfg, "profiles.jsonl"))
    bad = _judgement(judge.system_parts(systems[0]["answer"]), e1="not_supported")
    res = judge.run_judge_systems(cfg, FakeMotifProvider(responses=[json.dumps(bad)]), log=lambda *_: None)
    assert res["excluded"] == 1 and res["kept"] == len(systems) - 1
    kept = {p["incident_id"] for p in stages.read_systems(cfg)}
    assert systems[0]["incident_id"] not in kept
    assert {i for r in stages.group_profiles(cfg) for i in r["incidents"].split()} == kept
    rows = _read(out_file(cfg, "system_judgements.csv"))
    assert {r["system_decision"] for r in rows if r["incident_id"] == systems[0]["incident_id"]} == {"excluded"}


def test_judge_decision_rule():
    ok = {c: {"verdict": "pass"} for c in judge.CRITERIA}
    assert judge.motif_decision(ok, "pass") == "accept"
    assert judge.motif_decision(ok, "fail") == "reject"
    assert judge.motif_decision({**ok, "C3_necessity": {"verdict": "unclear"}}, "pass") == "unclear"
    assert judge.motif_decision({**ok, "C3_necessity": {"verdict": "unclear"}, "C1_evidence": {"verdict": "fail"}},
                                "pass") == "reject"


def test_of_two_same_candidates_the_stronger_is_kept():
    ok = {c: {"verdict": "pass"} for c in judge.CRITERIA}
    same = lambda o: {**ok, "C5_distinctness": {"verdict": "fail", "same_as": o}}
    chk = lambda n, v="pass": {"motif_validation": v, "matches_training_systems": f"{n} of 100"}
    out = judge.resolve_distinctness([("a", chk(9), same("b")), ("b", chk(3), same("a"))])
    assert (out["a"][0], out["b"][0]) == ("accept", "reject") and "weaker" in out["a"][2]
    bad = {**same("b"), "C1_evidence": {"verdict": "fail"}}
    out = judge.resolve_distinctness([("a", chk(9), bad), ("b", chk(3), same("a"))])
    assert (out["a"][0], out["b"][0]) == ("reject", "accept")
    assert judge.resolve_distinctness([("a", chk(9), same("M-old"))])["a"][0] == "reject"


def test_judge_votes_through_the_review_log_and_people_decide_unclear(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    n = len(stages.read_jsonl(out_file(cfg, "motifs.jsonl")))
    verdict = lambda **v: json.dumps({c: {"verdict": v.get(c, "pass"), "rationale": "r", "quote": "",
                                          **({"same_as": ""} if c == "C5_distinctness" else {})}
                                      for c in judge.CRITERIA})
    answers = [verdict(C3_necessity="unclear")] + [verdict(C1_evidence="fail")] * (n - 1)
    res = judge.run_judge_motifs(cfg, FakeMotifProvider(responses=answers), vocab, log=lambda *_: None)
    assert res["unclear"] == 1 and res["reject"] == n - 1
    name = judge.judge_name(cfg)
    sheet = Path(res["judge_sheet"])
    rows = _read(sheet)
    assert {r["role"] for r in rows} == {"judge"} and {r["reviewer"] for r in rows} == {name}
    open_rows = [r for r in rows if r["review_item"] == review.NEW and not r["decision"]]
    assert len(open_rows) == 1 and open_rows[0]["judge_decision"] == "unclear"
    out = review.apply(cfg, [sheet], vocab)
    assert out["rejected"] == n - 1 and out["pending"] == 1 and out["newly_accepted"] == []
    votes = [v for v in _staging(cfg, "review_votes.csv") if v["kind"] == "motif"]
    assert {v["role"] for v in votes} == {"judge"} and all("C1_evidence" in v["note"] for v in votes)
    human = review.export(cfg, reviewer="ann")
    todo = [r for r in _read(human) if r["review_item"] == review.NEW]
    assert [r["motif_id"] for r in todo] == [open_rows[0]["motif_id"]] and "C3_necessity: unclear" in todo[0]["judge_verdicts"]
    _write(human, _read(human), **{open_rows[0]["motif_id"]: {"decision": "accept"}})
    assert review.apply(cfg, [human], vocab)["newly_accepted"] == [open_rows[0]["motif_id"]]


def test_audit_sample_is_blind_and_compared_with_the_judge(cfg, vocab):
    cfg["judge"].update({"system_audit_count": 1, "motif_audit_all_up_to": 60})
    run_all(cfg, vocab)
    judge.run_judge_systems(cfg, FakeMotifProvider(), log=lambda *_: None)
    check.run_check(cfg, vocab)
    judge.run_judge_motifs(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    res = judge.audit_sample(cfg, "systems", ["ann", "bob"])
    assert res["sampled"] == 1 and len(res["sheets"]) == 2
    rows = _read(res["sheets"][0])
    assert "verdict" in rows[0] and not any("judge" in c for c in rows[0])
    assert rows[0]["incident_text"] and not rows[1]["incident_text"]
    fill = lambda path, verdicts: _fill(path, verdicts)
    fill(res["sheets"][0], ["supported"] * len(rows))
    fill(res["sheets"][1], ["supported"] * (len(rows) - 1) + ["not_supported"])
    s = judge.audit_compare(cfg, "systems", res["sheets"])
    assert s["agreement"]["ann vs judge"]["agreement"] == 1.0 and s["disagreements"] == 1
    assert s["agreement"]["ann vs bob"]["n"] == len(rows) and s["share_by_reviewer"]["ann"]["elements"]["share_supported"] == 1.0
    assert len(_read(out_file(cfg, "audit_systems_disagreements.csv"))) == 1
    m = judge.audit_sample(cfg, "motifs", ["ann"])
    mrows = _read(m["sheets"][0])
    assert m["sampled"] == len(stages.read_jsonl(out_file(cfg, "motif_judgements.jsonl")))
    assert {r["criterion"] for r in mrows} == set(judge.CRITERIA)
    assert "record:" in mrows[0]["evidence"] and mrows[0]["evidence_urls"] and not mrows[1]["evidence"]
    fill(m["sheets"][0], ["pass"] * len(mrows))
    assert judge.audit_compare(cfg, "motifs", m["sheets"])["agreement"]["ann vs judge"]["cohen_kappa"] == 1.0
    js = stages.read_jsonl(out_file(cfg, "motif_judgements.jsonl"))
    js[0]["judge_answer"] = {**js[0]["answer"], "C5_distinctness": {"verdict": "fail"}}
    out_file(cfg, "motif_judgements.jsonl").write_text("\n".join(json.dumps(j) for j in js) + "\n", encoding="utf-8")
    assert judge.audit_compare(cfg, "motifs", m["sheets"])["disagreements"] == 1
    with pytest.raises(SystemExit, match="already holds verdicts"):
        judge.audit_sample(cfg, "motifs", ["ann"])


def _fill(path, verdicts):
    rows = _read(path)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r, v in zip(rows, verdicts):
            w.writerow({**r, "verdict": v})


def test_motif_audit_sample_is_half_accepted_half_rejected(cfg):
    cfg["judge"].update({"motif_audit_all_up_to": 10, "motif_audit_min": 6, "motif_audit_fraction": 0.25})
    rows = [{"motif_id": f"M-{i:04d}", "version": "v1", "decision": "accept" if i < 4 else "reject"} for i in range(30)]
    rows.append({"motif_id": "M-9999", "version": "v1", "decision": "unclear"})
    out_file(cfg, "motif_judgements.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    picked = judge.sample_motifs(cfg)
    by = {r["motif_id"]: r["decision"] for r in rows}
    assert len(picked) == 8 and picked == judge.sample_motifs(cfg)
    assert sorted(by[m] for m, _ in picked) == ["accept"] * 4 + ["reject"] * 4


def test_cohen_kappa():
    assert judge.cohen_kappa([]) is None
    assert judge.cohen_kappa([("pass", "pass"), ("fail", "fail")]) == 1.0
    assert judge.cohen_kappa([("pass", "pass"), ("pass", "fail"), ("fail", "pass"), ("fail", "fail")]) == 0.0

