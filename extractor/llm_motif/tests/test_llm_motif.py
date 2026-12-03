import csv
import json
import os
import shutil
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Namespace, URIRef

from llm_mitigation.ontology import REPO_ROOT
from llm_motif import check, review, stages
from llm_motif.core import Vocab, check_structure, evidence_report
from llm_motif.fake import FakeMotifProvider

AK = Namespace("http://example.org/airkg#")


@pytest.fixture(scope="module")
def vocab():
    return Vocab()


def run_all(cfg, vocab, provider=None):
    provider = provider or FakeMotifProvider()
    s1 = stages.run_profiles(cfg, provider, vocab, log=lambda *_: None)
    stages.group_profiles(cfg)
    s2 = stages.run_motifs(cfg, provider, vocab, log=lambda *_: None)
    return provider, s1, s2


def test_scope_and_shortlist(cfg, vocab):
    incs = stages.load_incidents(cfg)
    assert [i["incident_id"] for i in incs] == ["aiid-1", "aiid-2"]           # aiid-3 has no GMF data
    sl = stages.build_risk_shortlist(cfg, incs, stages.load_risks(cfg))
    assert "r-toxic" in sl["aiid-1"]                                            # AIID's MIT label always offered
    assert len(sl["aiid-2"]) <= 2


def test_dry_run_makes_no_calls_and_shows_ontology(cfg, vocab):
    assert stages.dry_run(cfg, vocab, "profile") == 2
    text = (Path(cfg.path("output_dir")) / "prompts_preview" / "profile" / "aiid-1.md").read_text(encoding="utf-8")
    assert "Classes (`X < Y`" in text and "uses (object): Process -> " in text   # ontology given as fixed schema
    assert '"enum"' in text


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
            "contexts": [], "failure_point": "e2"}
    assert check_structure(good, vocab, "failure_point") == []


def test_structure_follows_boxology(vocab):
    """input -> process -> output: a process needs uses and produces; data and models are reached only through a
    process; an agent takes part in a process."""
    base = {"elements": [{"id": "e1", "class": "Data"}, {"id": "e2", "class": "Infer"}, {"id": "e3", "class": "Model"},
                         {"id": "e4", "class": "Data"}, {"id": "e5", "class": "Train"}, {"id": "e6", "class": "Agent"}],
            "flows": [{"from": "e2", "relation": "uses", "to": "e1"}, {"from": "e2", "relation": "uses", "to": "e3"},
                      {"from": "e2", "relation": "produces", "to": "e4"}, {"from": "e5", "relation": "uses", "to": "e1"},
                      {"from": "e5", "relation": "produces", "to": "e3"}, {"from": "e6", "relation": "participatedIn", "to": "e2"}],
            "contexts": [], "failure_point": "e4"}
    assert check_structure(base, vocab, "failure_point") == []                    # chained: training feeds inference
    no_output = dict(base, flows=[f for f in base["flows"] if not (f["from"] == "e2" and f["relation"] == "produces")])
    errs = check_structure(no_output, vocab, "failure_point")
    assert any("e2" in e and "no produces" in e for e in errs) and any("e4" in e and "not used or produced" in e for e in errs)
    no_input = dict(base, flows=[f for f in base["flows"] if f["from"] != "e5" or f["relation"] != "uses"])
    assert any("e5" in e and "no uses" in e for e in check_structure(no_input, vocab, "failure_point"))
    loose_agent = dict(base, flows=[f for f in base["flows"] if f["relation"] != "participatedIn"])
    assert any("agent e6" in e for e in check_structure(loose_agent, vocab, "failure_point"))
    direct = dict(base, flows=base["flows"] + [{"from": "e1", "relation": "uses", "to": "e4"}])   # data -> data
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
    gen = {r["architecture_classes"]: r for r in stages.group_profiles(cfg, vocab) if r["motif_level"] == "general"}
    assert gen["Data,Model,Process"]["incidents"] == "a1 a2"                    # LLM and NeuralNetwork group as Model
    assert gen["Data,Model,PersonalData,Process"]["incidents"] == "a3"          # personal data kept apart


def test_invalid_answer_retried_then_skipped(cfg, vocab):
    wrong = json.dumps({"elements": [{"id": "e1", "class": "Data", "label": "x", "evidence": ""},
                                     {"id": "e2", "class": "Data", "label": "y", "evidence": ""}],
                        "flows": [{"from": "e1", "relation": "uses", "to": "e2"}], "contexts": [], "failure_point": "",
                        "risks": [], "confidence": "low", "issues": []})
    p = FakeMotifProvider(responses=[wrong, "{not json", wrong, wrong])
    s = stages.run_profiles(cfg, p, vocab, log=lambda *_: None)
    assert s.get("skipped") == 2 and p.calls == 4                              # 1 retry each, then skip


def test_full_run_cached_and_reproducible(cfg, vocab):
    p, s1, s2 = run_all(cfg, vocab)
    assert s1["profiles"] == 2 and s2["motifs"] >= 1
    calls = p.calls
    out = Path(cfg.path("output_dir"))
    first = (out / "motifs.jsonl").read_text(encoding="utf-8")
    run_all(cfg, vocab, p)                                                     # same inputs -> all from cache
    assert p.calls == calls
    assert (out / "motifs.jsonl").read_text(encoding="utf-8") == first


def test_groups_below_min_support_are_not_abstracted(cfg, vocab):
    p = FakeMotifProvider()
    stages.run_profiles(cfg, p, vocab, log=lambda *_: None)
    cfg["group"]["min_support"] = 99
    rows = stages.group_profiles(cfg)
    assert rows and all(r["sent_to_llm"].startswith("no") for r in rows)
    calls = p.calls
    assert stages.run_motifs(cfg, p, vocab, log=lambda *_: None)["motifs"] == 0 and p.calls == calls
    cfg["group"]["min_support"] = 1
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
    _accept(sheet, rows, reviewer="")                                          # accepted without a reviewer
    with pytest.raises(SystemExit):
        review.apply(cfg, sheet, vocab)
    with pytest.raises(SystemExit):                                            # sheet with decisions is protected
        review.export(cfg)
    _accept(sheet, rows, reviewer="tester")
    res = review.apply(cfg, sheet, vocab)
    assert res["accepted"] == len(rows)
    # apply writes the reviewed motifs as RDF; validate it against the SHACL shapes
    g = _kg(cfg)
    motifs = set(g.subjects(RDF.type, AK.RiskMotif))
    assert len(motifs) == len(rows)
    for m in motifs:
        assert (m, AK.indicatesRisk, None) in g and (m, AK.manifestsAt, None) in g
    from pyshacl import validate
    data = check.tbox(vocab) + g
    for r in csv.DictReader(open(cfg.path("risks"), encoding="utf-8")):   # in the pipeline these come from the imports
        data.add((URIRef(r["iri"]), RDF.type, AK.Risk))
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
    """Regression: the provider was built from the whole config and sent effort={profile:..,abstract:..}."""
    from llm_mitigation.providers import AnthropicProvider
    from llm_motif.core import load_cfg, stage_cfg
    cfg = load_cfg()
    for stage in ("profile", "abstract"):
        prov = AnthropicProvider.__new__(AnthropicProvider)   # no SDK client, no API key needed
        prov.cfg = stage_cfg(cfg, stage)                       # what the CLI passes to get_provider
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
            for p in profiles]                       # fields that run_profiles adds
    (out / "profiles.jsonl").write_text("".join(json.dumps(p) + "\n" for p in full), encoding="utf-8")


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
    """Same shape; a context value shared by a subset forms a specific group under the general one."""
    cfg["group"].update({"min_support": 2, "specific_min_support": 2})
    _write_profiles(cfg, [
        _profile("a1", "r-a", ["Domain=healthcare", "Domain=media"]),
        _profile("a2", "r-a", ["Domain=healthcare"]),
        _profile("a3", "r-a", ["Domain=media"]),
        _profile("a4", "r-b", ["Domain=healthcare", "LifecycleStage=operation"]),
    ])
    rows = {(r["motif_level"], r["shared_context"] or r["top_risk"]): r for r in stages.group_profiles(cfg)}
    gen = rows[("general", "r-a")]
    assert gen["sent_to_llm"] == "yes" and gen["incidents"] == "a1 a2 a3"
    pd = rows[("specific", "Domain=healthcare")]
    assert pd["sent_to_llm"] == "yes" and pd["incidents"] == "a1 a2 a4" and pd["general_motif_id"] == gen["motif_id"]
    assert rows[("specific", "Domain=media")]["sent_to_llm"] == "yes"
    assert ("specific", "LifecycleStage=operation") not in rows               # class not used for specific groups
    assert rows[("general", "r-b")]["sent_to_llm"].startswith("no")           # one incident only


def test_specific_group_with_same_incidents_as_general_is_skipped(cfg):
    cfg["group"].update({"min_support": 2, "specific_min_support": 2})
    _write_profiles(cfg, [_profile("a1", "r-a", ["Domain=media"]), _profile("a2", "r-a", ["Domain=media"])])
    spec = [r for r in stages.group_profiles(cfg) if r["motif_level"] == "specific"]
    assert len(spec) == 1 and spec[0]["sent_to_llm"].startswith("no (same incidents")


def test_level_check_requires_context_but_not_the_general_motifs_structure():
    g = {"motif_level": "specific", "shared_context": "Domain=healthcare", "architecture_classes": "Data,Infer,Model"}
    parent = {"answer": _profile("p", "r-a", [])["answer"]}
    ok = dict(parent["answer"], contexts=[{"class": "Domain", "existing": "healthcare", "value": "x"}])
    assert stages.level_check(g, parent)(ok) == []
    assert any("context" in e for e in stages.level_check(g, parent)(dict(ok, contexts=[])))
    other = _profile("q", "r-a", ["Domain=healthcare"], model="LLM")["answer"]     # different structure, same context
    assert stages.level_check(g, parent)(other) == []                              # motifs are independent
    assert stages.level_check({"motif_level": "general"}, None)(other) == []


def test_vocab_follows_ontology_revision(vocab):
    """Data categories are element classes, Stakeholder is not a context, contexts have specific properties."""
    assert {"PersonalData", "SpecialCategoryPersonalData", "NonPersonalData"} <= set(vocab.element_classes)
    assert not {"Stakeholder", "DataCategory", "Objective"} & set(vocab.context_classes)
    assert vocab.context_property("Domain") == ("hasDomain", "system")
    assert vocab.context_property("RegulatoryContext") == ("hasRegulatoryContext", "system")
    assert vocab.context_property("Task") == ("hasTask", "workflow")
    assert vocab.context_property("LifecycleStage") == ("hasLifecycleStage", "workflow")
    assert vocab.context_property("Unknown") == ("hasApplicationContext", "workflow")


def test_profile_schema_and_prompt_offer_stakeholders(cfg, vocab):
    """affected_stakeholders: existing Stakeholder ids (+ new) in the schema, the list in the prompt; quotes are
    counted in the evidence check; the review sheet shows them per motif."""
    ids = [i for i, _ in vocab.stakeholders]
    assert "employee" in ids and "patient" in ids
    inc, _, _, user, schema = next(stages.plan_profiles(cfg, vocab, limit=1))
    st = schema["properties"]["affected_stakeholders"]
    assert st["items"]["properties"]["existing"]["enum"] == ids + ["new"]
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
    p = _profile("x1", "r-a", ["Domain=healthcare", "Task=chatbot"])
    g = check.build_graph(vocab, [p], [], {})
    base = vocab.base + "check/"
    wf, system = URIRef(base + "workflow/x1"), URIRef(base + "system/x1")
    assert (system, AK.hasDomain, AK.healthcare) in g and (wf, AK.hasTask, AK.chatbot) in g
    assert (wf, AK.hasApplicationContext, AK.healthcare) not in g


def test_personal_data_motif_matches_subclass_and_system_context(vocab):
    """Motif with a PersonalData element and a required domain matches a workflow that uses special-category
    data and whose system (not workflow) has the domain; a plain Data workflow does not match."""
    from pyshacl import validate
    from rdflib.namespace import SH
    risk = "http://example.org/airkg/risk/r-a"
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
    """check.detect (pre-filter + SHACL per motif) must give exactly the matches of one SHACL run over all pairs:
    subclass elements, system- vs workflow-level contexts, missing relations, agents and wrong contexts."""
    from pyshacl import validate
    from rdflib.namespace import SH
    risk = "http://example.org/airkg/risk/r-a"
    motifs = [_motif("m-pd", risk, ["PersonalData", "Model", "Infer", "Data"], ["Domain=healthcare"]),
              _motif("m-any", risk, ["Data", "Model", "Infer", "Data"], []),
              _motif("m-llm", risk, ["Data", "LLM", "Infer", "Data"], ["Task=chatbot"])]
    agent = _motif("m-agent", risk, ["Data", "Model", "Infer", "Data"], [])
    agent["answer"]["elements"].append({"id": "m5", "class": "Agent", "label": "operator"})
    agent["answer"]["flows"].append({"from": "m5", "relation": "participatedIn", "to": "m3"})
    motifs.append(agent)
    wfs = [_profile("sp", "r-a", ["Domain=healthcare"]), _profile("pl", "r-a", ["Domain=healthcare"]),
           _profile("llm", "r-a", ["Task=chatbot"], model="LLM"), _profile("nn", "r-a", ["Domain=education"]),
           _profile("noflow", "r-a", [])]
    wfs[0]["answer"]["elements"][0]["class"] = "SpecialCategoryPersonalData"
    wfs[4]["answer"]["flows"] = wfs[4]["answer"]["flows"][:1]                 # a relation the motifs need is missing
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


# ==================================================================== several classes per element (extra_classes)
def test_extra_classes_same_kind_other_branch_only(vocab):
    def one(cls, extra):
        a = _profile("x", "r-a", [])["answer"]
        a["elements"][0].update({"class": cls, "extra_classes": extra})
        return check_structure(a, vocab, "failure_point")
    assert one("Image", ["SpecialCategoryPersonalData", "UserInput"]) == []
    assert any("superclass" in e for e in one("Image", ["Data"]))                       # parent of a given class
    assert any("superclass" in e for e in one("TrainingData", ["FineTuningData"]))      # child of a given class
    assert any("not a kind of Data" in e for e in one("Image", ["LLM"]))                # other kind
    assert any("one class only" in e for e in one("Prediction", ["Retrieval"]))         # process: one class
    assert vocab.kind_of("Prediction") == "Process" and vocab.class_chain("Prediction") == ["Prediction", "Infer", "Process"]


def test_motif_with_extra_classes_needs_one_element_with_all_of_them(vocab):
    """A template element Image + PersonalData matches a workflow element that is both (or subclasses of both),
    not a workflow that has an Image and, separately, some personal data. The pre-filter stays a superset."""
    from pyshacl import validate
    from rdflib.namespace import SH
    risk = "http://example.org/airkg/risk/r-a"
    motif = _motif("m-img", risk, ["Image", "Model", "Infer", "Data"])
    motif["answer"]["elements"][0]["extra_classes"] = ["PersonalData"]
    both, split, plain = (_profile(i, "r-a", []) for i in ("both", "split", "plain"))
    both["answer"]["elements"][0].update({"class": "Image", "extra_classes": ["SpecialCategoryPersonalData", "UserInput"]})
    split["answer"]["elements"][0].update({"class": "Image", "extra_classes": []})
    split["answer"]["elements"][3].update({"class": "PersonalData", "extra_classes": []})   # personal data, but the output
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
    gen = {r["architecture_classes"] for r in stages.group_profiles(cfg, vocab) if r["motif_level"] == "general"}
    assert gen == {"Data,Model,PersonalData,Process"}


# ==================================================================== risk affects stakeholder (ak:affects)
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
        [("r-bias", "employee", "b1 b2"), ("r-toxic", "patient", "a1 a2")]       # r-toxic/employee: 1 incident only
    assert 'a1: "patients harmed"' in rows[1]["llm_notes"]
    assert _read(out / review.NEW_STAKEHOLDERS)[0]["proposed_stakeholder"] == "Jane Doe"   # for the team only
    sheet = out / "review_sheet_ann.csv"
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
    assert (vote["reviewer"], vote["evidence"]) == ("ann", "a1 a2")          # who and which incidents: in the log
    staged = "".join(p.read_text(encoding="utf-8") for p in Path(cfg.path("accepted_dir")).glob("*.*"))
    assert "Jane Doe" not in staged                                              # proposed names never staged
    # accepted: not offered again; rejected: only again with a new incident
    assert not [r for r in _read(review.export(cfg, reviewer="bob")) if r["review_item"] == review.AFFECTS]
    ps.append(dict(_profile("b3", "r-bias", []), answer={**_profile("b3", "r-bias", [])["answer"], "affected_stakeholders":
                                                          [{"existing": "employee", "value": "staff", "evidence": ""}]}))
    _write_profiles(cfg, ps)
    again = [r for r in _read(review.export(cfg, reviewer="bob", force=True)) if r["review_item"] == review.AFFECTS]
    assert [(r["linked_to"], r["based_on_incidents"]) for r in again] == [("employee", "b1 b2 b3")]
    assert "rejected by ann" in again[0]["previously_rejected"] and "not specific to the risk" in again[0]["previously_rejected"]


def test_risk_leads_to_risk_from_reports_reviewed_in_the_same_sheet(cfg, vocab):
    """Cause -> effect sequences that incident reports state become `risk leads to risk` rows in the same review
    sheet; accepted ones become ak:leadsTo in the shared risk-links table."""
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
    assert 'a1: "biased output led to abuse"' in rows[0]["llm_notes"]               # reverse pair: 1 incident only
    _write(sheet, _read(sheet), **{"": {"decision": "accept"}})
    assert review.apply(cfg, [sheet], vocab)["risk_links"] == 1
    links = list(_kg(cfg).subject_objects(AK.leadsTo))
    assert [(str(s).rsplit("/", 1)[-1], str(o).rsplit("/", 1)[-1]) for s, o in links] == [("r-bias", "r-toxic")]
    assert not [r for r in _read(review.export(cfg, reviewer="bob")) if r["review_item"] == review.LEADS]


# ==================================================================== review model: votes -> status -> KG
def _accept_all(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    sheet = review.export(cfg)
    _write(sheet, _read(sheet), **{"*": {"decision": "accept", "reviewer": "ann"}})
    review.apply(cfg, sheet, vocab)
    return sorted(_motifs(cfg))


def _sheet(cfg, who, **changes):
    """Export `who`'s sheet (with every accepted motif), set decisions, return its path."""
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
    assert S([vote("ann", "accept", "1")], q=2) == V.PENDING                               # quorum
    assert S([vote("ann", "accept", "1"), vote("bob", "reject", "2")]) == V.CONTESTED      # 1/2 < 2/3
    three = [vote("ann", "accept", "1"), vote("bob", "reject", "2"), vote("cy", "accept", "3")]
    assert S(three) == V.ACCEPTED                                                          # 2/3
    assert S(three[::-1]) == V.ACCEPTED                                                    # order of arrival irrelevant
    assert S(three + [vote("ann", "reject", "4")]) == V.REJECTED                           # ann changed her mind
    rej = [vote("ann", "reject", "1"), vote("bob", "reject", "2")]
    assert S(rej) == V.REJECTED and S(rej, ev=("a1", "a2", "a3")) == V.PENDING             # new incident voids rejects
    adj = vote("zed", "accept", "5", role="adjudicator")
    assert S(rej + [adj]) == V.ACCEPTED and S(rej + [adj, vote("bob", "reject", "6")]) == V.REJECTED   # newest decides


def test_replay_hysteresis_keeps_an_accepted_motif_while_contested():
    from fractions import Fraction
    from llm_motif import accepted as V
    vote = lambda who, d, t: {"kind": "motif", "item": "M-1", "version": "v1", "reviewer": who, "role": "reviewer",
                              "decision": d, "voted_at": t, "evidence": "a1", "risk_located_at_ids": "", "replaced_by": "",
                              "reasons": "", "url": "", "note": ""}
    run = lambda vs: V.replay(vs, [("v1", "0", ["a1"])], 1, Fraction(2, 3))
    accepted = [vote("ann", "accept", "1")]
    assert run(accepted).active
    late = run(accepted + [vote("bob", "reject", "2")])                     # 1:1 -> contested, stays in the KG
    assert late.status.status == V.CONTESTED and late.active
    gone = run(accepted + [vote("bob", "reject", "2"), vote("cy", "reject", "3")])     # 1:2 -> rejected -> deprecated
    assert not gone.active and gone.ever_active and gone.ended == "3"
    never = run([vote("bob", "reject", "1"), vote("ann", "accept", "2")])   # contested, never accepted: not in the KG
    assert not never.active and not never.ever_active


def test_late_sheets_change_of_mind_and_reapply(cfg, vocab):
    """Sheets arrive at different times and repeatedly; the KG always equals the status of all votes so far."""
    keys = _accept_all(cfg, vocab)
    old = keys[0]
    out = Path(cfg.path("output_dir"))
    ann = out / "review_sheet.csv"
    assert review.apply(cfg, ann, vocab)["votes_added"] == 0                 # the same sheet again: no change
    bob = _sheet(cfg, "bob", **{old: {"decision": "reject", "review_note": "too generic"}})
    res = review.apply(cfg, [bob], vocab)                                    # 1 accept : 1 reject -> contested
    assert res["accepted_but_contested"] == 1 and res["adjudication_waiting"] == 1
    assert not _motifs(cfg)[old]["deprecated"]                                # hysteresis: still active
    assert [r["motif_id"] for r in _read(review.adjudication_path(cfg))] == [old]
    cy = _sheet(cfg, "cy", **{old: {"decision": "reject"}})
    res = review.apply(cfg, [cy], vocab)                                     # 1 : 2 -> rejected -> deprecated
    assert res["newly_deprecated"] == [old]
    m = _motifs(cfg)
    assert m[old]["deprecated"] and m[old]["deprecated_at"] and len(m) == len(keys)   # never deleted
    # applying everything again, in another order, gives the same KG
    from rdflib.compare import isomorphic
    before = _kg(cfg)
    res = review.apply(cfg, [cy, ann, bob], vocab)
    assert res["votes_added"] == 0 and isomorphic(_kg(cfg), before)
    # bob and cy change their minds (the motif is offered again as reopened): active again, the same IRI
    p_bob = _sheet(cfg, "bob", **{old: {"decision": "accept"}})
    review.apply(cfg, [p_bob, _sheet(cfg, "cy", **{old: {"decision": "accept"}})], vocab)
    assert not _motifs(cfg)[old]["deprecated"]
    copy = out / "review_sheet_bob_copy.csv"                          # one reviewer, two answers in one apply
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
    assert len(st) == len(keys)                                                    # nothing deleted
    assert st[old]["deprecated"] and st[old]["replaced_by"] == new and not st[new]["deprecated"]
    assert (st[new]["iri"], Namespace("http://purl.org/dc/terms/").replaces, st[old]["iri"]) in _kg(cfg)
    assert "merged" in {v["note"] for v in _staging(cfg, "review_votes.csv") if v["item"] == old}
    # a deprecated motif is not detected, not proposed again, not a reference, not offered for review
    res = check.run_check(cfg, vocab)
    assert res["deprecated_motifs"] == 1 and res["accepted_motifs"] == len(keys) - 1
    assert old not in {r["motif_id"] for r in _read(out / "extensions.csv")}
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
    rows = [r for r in _read(risks_path) if r["nexus_id"] != gone]                # the catalogue dropped the risk
    with open(risks_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    assert check.run_check(cfg, vocab)["accepted_motifs_flagged_for_review"] >= 1
    sheet = review.export(cfg, reviewer="bob")
    ch = {r["motif_id"]: r for r in _read(sheet) if r["review_item"] == review.CHANGE}
    assert "risk_missing" in ch[m0_id]["proposed_change"]
    _write(sheet, _read(sheet), **{"*": {"decision": "accept", "review_note": "risk renamed, keep"}})    # keep
    res = review.apply(cfg, [sheet], vocab)
    assert res["newly_deprecated"] == [] and not any(m["deprecated"] for m in _motifs(cfg).values())
    check.run_check(cfg, vocab)                                                      # same flags again ...
    assert not [r for r in _read(review.export(cfg, reviewer="cy")) if r["review_item"] == review.CHANGE]   # ... reviewed


def test_shacl_ignores_deprecated_motifs(vocab):
    from pyshacl import validate
    from rdflib import Literal
    from rdflib.namespace import OWL, SH, XSD
    risk = "http://example.org/airkg/risk/r-a"
    motifs = [_motif("live", risk, ["Data", "Model", "Infer", "Data"]), _motif("gone", risk, ["Data", "Model", "Infer", "Data"])]
    g = check.build_graph(vocab, [_profile("w1", "r-a", [])], motifs, {})
    g.add((URIRef(vocab.base + "check/motif/gone"), OWL.deprecated, Literal(True, datatype=XSD.boolean)))
    shapes = Graph().parse(REPO_ROOT / vocab.pcfg["ontology"]["shapes"])
    _, res, _ = validate(g, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    fired = {str(res.value(r, SH.value)).rsplit("/", 1)[-1] for r in res.subjects(RDF.type, SH.ValidationResult)
             if res.value(r, SH.sourceShape) == AK.MotifDetectionShape}
    assert fired == {"live"}


# ==================================================================== controlled vocabulary: task hierarchy, new values
def test_required_task_is_met_by_a_narrower_task(vocab):
    """A motif that requires perception_and_recognition matches a workflow with object_detection (skos:broader*),
    both in the SHACL shape and in the pre-filter; an unrelated task does not match."""
    assert "perception_and_recognition" in vocab.ancestors["object_detection"]
    risk = "http://example.org/airkg/risk/r-a"
    motifs = [_motif("perceive", risk, ["Data", "Model", "Infer", "Data"], ["Task=perception_and_recognition"])]
    wfs = [_profile("car", "r-a", ["Task=object_detection"]), _profile("bot", "r-a", ["Task=chatbot"])]
    assert [w["incident_id"] for w in check.candidates(vocab, wfs, motifs)["perceive"]] == ["car"]
    assert check.detect(vocab, wfs, motifs, {}) == {"perceive": {"car"}}


def test_new_context_value_needs_a_parent(vocab):
    base = _profile("x", "r-a", [])["answer"]
    new = lambda parent: dict(base, contexts=[{"class": "Task", "existing": "new", "value": "lane keeping", "broader": parent}])
    assert any("needs `broader`" in e for e in check_structure(new(""), vocab, "failure_point"))
    assert any("needs `broader`" in e for e in check_structure(new("healthcare"), vocab, "failure_point"))   # wrong class
    assert check_structure(new("object_detection"), vocab, "failure_point") == []


def test_new_context_value_reviewed_and_added_under_its_parent(cfg, vocab):
    ps = [_profile(i, "r-toxic", []) for i in ("a1", "a2")]
    for p in ps:
        p["answer"]["contexts"] = [{"class": "Task", "existing": "new", "value": "Lane keeping", "broader": "object_detection",
                                    "rationale": "the car keeps its lane from camera input"}]
    _write_profiles(cfg, ps)
    sheet = review.export(cfg, reviewer="ann")
    rows = [r for r in _read(sheet) if r["review_item"] == review.NEWCTX]
    assert [(r["context_value"], r["linked_to"], r["based_on_incidents"]) for r in rows] == [("Task=Lane keeping", "object_detection", "a1 a2")]
    _write(sheet, _read(sheet), **{"": {"decision": "accept", "linked_to": "perception_and_recognition"}})   # parent corrected
    assert review.apply(cfg, [sheet], vocab)["new_context_values"] == 1
    from rdflib.namespace import SKOS
    (value, parent), = list(_kg(cfg).subject_objects(SKOS.broader))
    assert str(value).endswith("/context/task/lane-keeping") and parent == AK.perception_and_recognition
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
    assert '"evidence": "' not in stored                                     # no quotes from the incident text
    g = Graph().parse(check.export_systems(cfg, vocab))                     # evaluation dataset: every profile
    assert len(set(g.subjects(RDF.type, AK.AIWorkflow))) == len(stages.read_jsonl(Path(cfg.path("output_dir")) / "profiles.jsonl"))


def test_covered_by_marks_narrower_same_risk_motifs_only():
    from llm_motif.check import covered_by
    motifs = [{"motif_key": k, "answer": {"risk_id": r}} for k, r in
              [("gen", "r-a"), ("spec", "r-a"), ("other", "r-b"), ("dupa", "r-c"), ("dupb", "r-c")]]
    # motif -> templates it fires on: gen fires on spec's template (spec is narrower); other fires on spec too,
    # but has another risk; dupa and dupb have identical requirements
    on_templates = {"gen": {"gen", "spec"}, "spec": {"spec"}, "other": {"other", "spec"},
                    "dupa": {"dupa", "dupb"}, "dupb": {"dupa", "dupb"}}
    assert covered_by(motifs, on_templates) == {"spec": ["gen"], "dupb": ["dupa"]}


# ==================================================================== evolving KG: apply adds, never replaces
def _read(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def _write(path, rows, **changes):
    """Write sheet rows back; `changes` maps motif_id (or '*') to the fields to set."""
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({**r, **changes.get(r["motif_id"], changes.get("*", {}))})


def _staging(cfg, name):
    """A CSV in staging/ (review_votes.csv, profiled_incidents.csv)."""
    return _read(Path(cfg.path("accepted_dir")) / name)


def _kg(cfg):
    """The reviewed knowledge that `apply` writes as RDF (staging/accepted_motifs.ttl)."""
    p = Path(cfg.path("accepted_dir")) / "accepted_motifs.ttl"
    return Graph().parse(p) if p.exists() else Graph()


def _motifs(cfg):
    """identifier -> {deprecated, deprecated_at, replaced_by, located, sources, elements, comment} from the RDF."""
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
    """Who accepted a motif, from the review log (reviewer identities are not in the KG)."""
    return {v["reviewer"] for v in _staging(cfg, "review_votes.csv") if v["item"] == motif_id and v["decision"] == "accept"}


def test_apply_keeps_accepted_motifs_and_adds_new_ones(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    rows = _read(review.export(cfg, reviewer="ann"))
    assert len(rows) >= 2 and all(r["review_item"] == review.NEW and r["reviewer"] == "ann" for r in rows)
    first = rows[0]["motif_id"]
    sheet_ann = Path(cfg.path("output_dir")) / "review_sheet_ann.csv"
    _write(sheet_ann, rows, **{first: {"decision": "accept"}})
    assert review.apply(cfg, [sheet_ann], vocab)["newly_accepted"] == [first]
    # the next sheet does not offer the accepted motif again
    bob = _read(review.export(cfg, reviewer="bob"))
    assert first not in {r["motif_id"] for r in bob}
    sheet_bob = Path(cfg.path("output_dir")) / "review_sheet_bob.csv"
    _write(sheet_bob, bob, **{"*": {"decision": "accept"}})
    res = review.apply(cfg, [sheet_ann, sheet_bob], vocab)        # ann's old sheet again: its votes are already in the log
    assert sorted(res["newly_accepted"]) == sorted(r["motif_id"] for r in bob)
    assert len(_motifs(cfg)) == len(rows) and _reviewers(cfg, first) == {"ann"}
    assert len(_staging(cfg, "review_votes.csv")) == len(rows)    # one vote per decision, no duplicates


def test_new_incident_matching_an_accepted_motif_extends_it(cfg, vocab):
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    sheet = review.export(cfg)
    rows = _read(sheet)
    _write(sheet, rows, **{"*": {"decision": "accept", "reviewer": "ann"}})
    review.apply(cfg, sheet, vocab)
    n_elements = sum(m["elements"] for m in _motifs(cfg).values())
    # a new incident with the same architecture arrives
    out = Path(cfg.path("output_dir"))
    profiles = stages.read_jsonl(out / "profiles.jsonl")
    new = dict(profiles[0], incident_id="aiid-9", title="New incident", url="https://incidentdatabase.ai/cite/9/")
    (out / "profiles.jsonl").write_text("".join(json.dumps(p) + "\n" for p in profiles + [new]), encoding="utf-8")
    res = check.run_check(cfg, vocab)
    assert res["accepted_motifs"] == len(rows) and res["motifs"] == 0     # nothing proposed again
    ext = _read(review.export(cfg, reviewer="bob"))
    assert ext and all(r["review_item"] == review.EXTEND for r in ext)
    assert {r["motif_id"] for r in ext if r["based_on_incidents"] == "aiid-9"} == {r["motif_id"] for r in rows}
    # bob accepts the new incident and rejects the other matches (old incidents of other motifs)
    sheet_bob = out / "review_sheet_bob.csv"
    with open(sheet_bob, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ext[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({**r, "decision": "accept" if r["based_on_incidents"] == "aiid-9" else "reject"} for r in ext)
    n_other = sum(1 for r in ext if r["based_on_incidents"] != "aiid-9")
    res = review.apply(cfg, [sheet_bob], vocab)
    assert res["accepted"] == len(rows) and res["rejected"] == n_other and res["newly_accepted"] == []
    assert all(any(s.endswith("/cite/9/") for s in m["sources"]) for m in _motifs(cfg).values())
    assert {v["reviewer"] for v in _staging(cfg, "review_votes.csv") if v["kind"] == "source" and v["decision"] == "accept"} == {"bob"}
    assert sum(m["elements"] for m in _motifs(cfg).values()) == n_elements  # structure unchanged
    assert check.run_check(cfg, vocab)["extension_candidates"] == 0        # accepted -> source; rejected -> not offered again


def test_rejected_motif_hidden_until_its_group_has_a_new_incident(cfg, vocab):
    cfg["group"].update({"min_support": 2})
    _write_profiles(cfg, [_profile("a1", "r-toxic", []), _profile("a2", "r-toxic", [])])
    gid = next(r["motif_id"] for r in stages.group_profiles(cfg) if r["motif_level"] == "general")
    stages.run_motifs(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    out = Path(cfg.path("output_dir"))
    sheet = out / "review_sheet_ann.csv"
    _write(sheet, _read(review.export(cfg, reviewer="ann")), **{gid: {"decision": "reject", "review_note": "R4 too general"}})
    assert review.apply(cfg, [sheet], vocab)["rejected"] == 1
    vote = next(v for v in _staging(cfg, "review_votes.csv") if v["item"] == gid)
    assert (vote["decision"], vote["evidence"], vote["note"]) == ("reject", "a1 a2", "R4 too general")
    # same incidents again: not sent to the LLM, not on the sheet
    row = next(r for r in stages.group_profiles(cfg) if r["motif_id"] == gid)
    assert row["sent_to_llm"].startswith("no (rejected before")
    assert gid not in {r["motif_id"] for r in _read(review.export(cfg, reviewer="bob", force=True))}
    # a new incident joins the group: offered again, with the earlier rejection shown
    _write_profiles(cfg, [_profile(i, "r-toxic", []) for i in ("a1", "a2", "a3")])
    assert next(r for r in stages.group_profiles(cfg) if r["motif_id"] == gid)["sent_to_llm"] == "yes"
    stages.run_motifs(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    again = next(r for r in _read(review.export(cfg, reviewer="bob", force=True)) if r["motif_id"] == gid)
    assert "rejected by ann" in again["previously_rejected"] and "(R4 too general)" in again["previously_rejected"]
    assert "open again" in again["previously_rejected"]


def test_accepted_general_motif_not_abstracted_again_but_parent_of_specific(cfg, vocab):
    cfg["group"].update({"min_support": 2, "specific_min_support": 3})
    _write_profiles(cfg, [_profile("a1", "r-toxic", ["Domain=healthcare"]), _profile("a2", "r-toxic", ["Domain=healthcare"]),
                          _profile("a3", "r-toxic", []), _profile("a4", "r-bias", ["Domain=healthcare"])])
    rows = stages.group_profiles(cfg)
    gen = next(r for r in rows if r["motif_level"] == "general" and r["top_risk"] == "r-toxic")
    stages.run_motifs(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    sheet = Path(cfg.path("output_dir")) / "review_sheet_ann.csv"
    _write(sheet, _read(review.export(cfg, reviewer="ann")), **{gen["motif_id"]: {"decision": "accept"}})
    assert review.apply(cfg, [sheet], vocab)["newly_accepted"] == [gen["motif_id"]]
    rows = {r["motif_id"] or r["motif_hash"]: r for r in stages.group_profiles(cfg)}
    assert rows[gen["motif_id"]]["sent_to_llm"] == "no (already accepted)"
    planned = list(stages.plan_motifs(cfg, vocab))
    assert gen["motif_id"] not in {g["motif_id"] for g, *_ in planned}               # no LLM call for it
    spec = [(g, parent) for g, _, parent, *_ in planned if g["motif_level"] == "specific"]
    assert spec and all(p and p.get("accepted") and p["motif_key"] == gen["motif_id"] for _, p in spec)


def test_extension_only_for_incidents_profiled_after_acceptance(cfg, vocab):
    """Baseline: incidents already profiled when the motif was accepted are not offered as new sources."""
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    sheet = review.export(cfg)
    _write(sheet, _read(sheet), **{"*": {"decision": "accept", "reviewer": "ann"}})
    review.apply(cfg, sheet, vocab)
    from rdflib.namespace import DCTERMS
    assert all(_kg(cfg).value(m["iri"], DCTERMS.dateAccepted) for m in _motifs(cfg).values())
    ledger = {r["incident_id"]: r["first_profiled"] for r in _staging(cfg, "profiled_incidents.csv")}
    out = Path(cfg.path("output_dir"))
    profiles = stages.read_jsonl(out / "profiles.jsonl")
    assert set(ledger) == {p["incident_id"] for p in profiles}
    # an old incident that matches but is not a source of every motif stays out; a later one is offered
    new = dict(profiles[0], incident_id="aiid-9", title="New", url="https://incidentdatabase.ai/cite/9/")
    (out / "profiles.jsonl").write_text("".join(json.dumps(p) + "\n" for p in profiles + [new]), encoding="utf-8")
    acc_mod = __import__("llm_motif.accepted", fromlist=["update_ledger"])
    led_path = Path(cfg.path("accepted_dir")) / "profiled_incidents.csv"
    rows = _read(led_path) + [{"incident_id": "aiid-9", "first_profiled": "2999-01-01T00:00:00"}]
    with open(led_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["incident_id", "first_profiled"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    res = check.run_check(cfg, vocab)
    ext = _read(out / "extensions.csv")
    assert ext and {e["incident_id"] for e in ext} == {"aiid-9"}
    assert acc_mod.update_ledger(cfg, ["aiid-9"]) == 0                       # first date is kept
    assert res["extension_candidates"] == len(ext)


def test_contested_items_wait_for_the_adjudicator(cfg, vocab):
    """1 accept : 1 reject is below θ = 2/3 either way: contested, not in the KG, listed in adjudication.csv.
    The adjudicator's vote decides; filled decisions survive a rewrite of the file."""
    run_all(cfg, vocab)
    check.run_check(cfg, vocab)
    out = Path(cfg.path("output_dir"))
    keys = [r["motif_id"] for r in _read(review.export(cfg, reviewer="ann"))]
    assert len(keys) >= 2
    first, second = keys[0], keys[1]
    _write(out / "review_sheet_ann.csv", _read(review.export(cfg, reviewer="ann", force=True)),
           **{"*": {"decision": "accept"}})
    _write(out / "review_sheet_bob.csv", _read(review.export(cfg, reviewer="bob")),
           **{"*": {"decision": "accept"}, first: {"decision": "reject", "review_note": "too general"}})
    sheets = [out / "review_sheet_ann.csv", out / "review_sheet_bob.csv"]
    st = review.status(cfg, sheets)                                    # dry run: nothing in staging yet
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
    assert _read(review.adjudication_path(cfg))[0]["final_decision"] == "accept"      # kept on rewrite
    res = review.apply(cfg, sheets, vocab)
    assert res["decided_by_adjudication"] == 1 and res["newly_accepted"] == [first]
    assert first in _motifs(cfg)
    adj_votes = [v for v in _staging(cfg, "review_votes.csv") if v["item"] == first and v["role"] == "adjudicator"]
    assert [(v["reviewer"], v["decision"]) for v in adj_votes] == [("cy", "accept")]
    # the KG names who accepted (ak:reviewedBy, ak:adjudicatedBy) instead of the LLM run (no prov:wasGeneratedBy);
    # bob rejected the adjudicated motif, so he is not named on it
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
    _write(out / "review_sheet_ann.csv", _read(review.export(cfg, reviewer="ann")), **{"*": {"decision": "accept"}})
    res = review.apply(cfg, [out / "review_sheet_ann.csv"], vocab)
    assert res["pending"] == res["rows_decided"] and res["motifs_in_kg"] == 0          # one reviewer is not enough
    _write(out / "review_sheet_bob.csv", _read(review.export(cfg, reviewer="bob")), **{"*": {"decision": "accept"}})
    res = review.apply(cfg, [out / "review_sheet_bob.csv"], vocab)                     # arrives later, alone
    assert res["motifs_in_kg"] == res["rows_decided"] and res["pending"] == 0
    cfg["review"] = {"threshold": "1/2"}
    with pytest.raises(SystemExit, match="threshold"):
        review.apply(cfg, [out / "review_sheet_bob.csv"], vocab)


# ==================================================================== readable IDs, architecture text
def test_readable_ids_are_stable_and_plain_numbers_for_every_level(cfg):
    cfg["group"].update({"min_support": 2, "specific_min_support": 2})
    _write_profiles(cfg, [_profile("a1", "r-a", ["Domain=healthcare"]),
                          _profile("a2", "r-a", []), _profile("a3", "r-a", ["Domain=healthcare"]),
                          _profile("a4", "r-b", ["Domain=healthcare"])])
    rows = {(r["motif_level"], r["shared_context"] or r["top_risk"]): r for r in stages.group_profiles(cfg)}
    gen, spec = rows[("general", "r-a")], rows[("specific", "Domain=healthcare")]
    assert gen["motif_id"] == "M-0001" and spec["motif_id"] == "M-0002"       # no M-0001.1: motifs are independent
    assert spec["general_motif_id"] == "M-0001"                                # derivation kept for the reviewer
    assert rows[("general", "r-b")]["motif_id"] == ""                  # not sent to the LLM: no ID used up
    # a new profile adds a new group; existing IDs do not change
    _write_profiles(cfg, [_profile("a1", "r-a", ["Domain=healthcare"]), _profile("a2", "r-a", []),
                          _profile("a3", "r-a", ["Domain=healthcare"]),
                          _profile("a4", "r-b", ["Domain=healthcare"]), _profile("a5", "r-b", [])])
    again = {(r["motif_level"], r["shared_context"] or r["top_risk"]): r["motif_id"] for r in stages.group_profiles(cfg)}
    assert again[("general", "r-a")] == "M-0001" and again[("specific", "Domain=healthcare")] == "M-0002"
    assert again[("general", "r-b")] == "M-0003"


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
    a["manifests_at"] = ["m1", "m4"]                                      # several locations: each is marked
    assert structure_text(a).startswith("user prompt (Data) [!] + chat model (LLM) -> ") and "answer (Data) [!]" in structure_text(a)


def test_motif_located_at_several_elements_and_reviewer_can_correct_it(cfg, vocab):
    """manifestsAt is a list: the LLM may name several elements, the reviewer may change them in
    risk_located_at_ids, and every element ends up as its own manifestsAt (staging table + KG)."""
    from llm_motif.core import check_structure
    run_all(cfg, vocab)
    out = Path(cfg.path("output_dir"))
    motifs = stages.read_jsonl(out / "motifs.jsonl")
    m = motifs[0]
    assert check_structure(dict(m["answer"], manifests_at=["m1", "m9"]), vocab, "manifests_at")      # unknown id
    m["answer"]["manifests_at"] = ["m1", "m4"]                    # the LLM names two locations
    (out / "motifs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in motifs), encoding="utf-8")
    check.run_check(cfg, vocab)
    rows = _read(review.export(cfg, reviewer="ann"))
    row = next(r for r in rows if r["motif_id"] == m["motif_key"])
    assert row["risk_located_at_ids"] == "m1 m4" and row["risk_appears_at"].count(";") == 1
    sheet = out / "review_sheet_ann.csv"
    _write(sheet, rows, **{m["motif_key"]: {"decision": "accept", "risk_located_at_ids": "m3 m4"}})   # corrected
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
    _write(out / "review_sheet_ann.csv", rows, **{key: {"decision": "accept", "risk_located_at_ids": "m9"}})
    with pytest.raises(SystemExit, match="must be element ids of the motif"):
        review.apply(cfg, [out / "review_sheet_ann.csv"], vocab)
    llm = rows[0]["risk_located_at_ids"].split()
    located = lambda: _motifs(cfg)[key]["located"]
    bob, cy = _read(review.export(cfg, reviewer="bob")), _read(review.export(cfg, reviewer="cy"))
    _write(out / "review_sheet_ann.csv", rows, **{key: {"decision": "accept", "risk_located_at_ids": "m1"}})
    _write(out / "review_sheet_bob.csv", bob, **{key: {"decision": "accept", "risk_located_at_ids": "m3"}})
    review.apply(cfg, [out / "review_sheet_ann.csv", out / "review_sheet_bob.csv"], vocab)
    assert located() == sorted(llm)                               # 1 : 1 tie between corrections keeps the LLM's
    _write(out / "review_sheet_cy.csv", cy, **{key: {"decision": "accept", "risk_located_at_ids": "m3"}})
    review.apply(cfg, [out / "review_sheet_cy.csv"], vocab)
    assert located() == ["m3"]                                    # majority of the accepting votes


def test_agent_participates_in_process(vocab):
    """participatedIn (Agent -> Process) is checked like uses/produces and shown in the architecture text."""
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
    """MotifDetectionShape compares participatedIn like uses/produces: a workflow without the human step does not match."""
    from pyshacl import validate
    onto = REPO_ROOT / "ontology" / "new_design"
    base = Graph().parse(onto / "airkg.ttl")
    shapes = Graph().parse(onto / "shapes.ttl")
    ttl = """@prefix : <http://example.org/airkg#> .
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
