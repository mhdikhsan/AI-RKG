import json
from pathlib import Path

import pytest
from rdflib import Graph, Namespace, URIRef

from llm_mitigation.ontology import REPO_ROOT
from llm_profile import stages
from llm_profile.core import Vocab, check_structure, evidence_report, out_file
from llm_profile.fake import FakeMotifProvider

AK = Namespace("http://example.org/airkg#")


@pytest.fixture(scope="module")
def vocab():
    return Vocab()


def run_profiles(cfg, vocab, provider=None):
    provider = provider or FakeMotifProvider()
    return provider, stages.run_profiles(cfg, provider, vocab, log=lambda *_: None)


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
    assert check_structure(dict(good, contexts=[]), vocab, "failure_point") == []  # Task is optional
    assert any("2 Task values" in e for e in check_structure(dict(good, contexts=[TASK, TASK]), vocab, "failure_point"))
    edu = {"class": "Domain", "existing": "education", "value": "", "broader": "", "rationale": ""}
    assert check_structure(dict(good, contexts=[TASK, edu, edu]), vocab, "failure_point") == []  # one value, two branches


def test_structure_follows_boxology(vocab):
    base = {"elements": [{"id": "e1", "class": "Data"}, {"id": "e2", "class": "Infer"}, {"id": "e3", "class": "Model"},
                         {"id": "e4", "class": "Data"}, {"id": "e5", "class": "Train"}, {"id": "e6", "class": "Agent"}],
            "flows": [{"from": "e2", "relation": "uses", "to": "e1"}, {"from": "e2", "relation": "uses", "to": "e3"},
                      {"from": "e2", "relation": "produces", "to": "e4"}, {"from": "e5", "relation": "uses", "to": "e1"},
                      {"from": "e5", "relation": "produces", "to": "e3"}, {"from": "e6", "relation": "participatedIn", "to": "e2"}],
            "contexts": [TASK], "failure_point": "e4"}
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


def test_invalid_answer_retried_then_skipped(cfg, vocab):
    wrong = json.dumps({"elements": [{"id": "e1", "class": "Data", "label": "x", "evidence": ""},
                                     {"id": "e2", "class": "Data", "label": "y", "evidence": ""}],
                        "flows": [{"from": "e1", "relation": "uses", "to": "e2"}], "contexts": [], "failure_point": "",
                        "risks": [], "confidence": "low", "issues": []})
    p = FakeMotifProvider(responses=[wrong, "{not json", wrong, wrong])
    s = stages.run_profiles(cfg, p, vocab, log=lambda *_: None)
    assert s.get("skipped") == 2 and p.calls == 4                              # 1 retry each, then skip


def test_full_run_cached_and_reproducible(cfg, vocab):
    p, s = run_profiles(cfg, vocab)
    assert s["profiles"] == 2
    calls = p.calls
    first = (out_file(cfg, "profiles.jsonl")).read_text(encoding="utf-8")
    run_profiles(cfg, vocab, p)
    assert p.calls == calls
    assert (out_file(cfg, "profiles.jsonl")).read_text(encoding="utf-8") == first


def test_parallel_profiles_match_sequential(cfg, vocab, tmp_path):
    stages.run_profiles(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
    first = out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8")
    cfg["paths"]["cache_dir"] = str(tmp_path / "cache_parallel")
    cfg["concurrency"] = 4
    p = FakeMotifProvider()
    s = stages.run_profiles(cfg, p, vocab, log=lambda *_: None)
    assert p.calls > 0 and s["called"] == p.calls and out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8") == first


def test_replay_rebuilds_from_cache_and_stops_on_miss(cfg, vocab):
    from llm_profile.fake import get_provider
    run_profiles(cfg, vocab)
    first = out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8")
    cfg["replay"] = True
    run_profiles(cfg, vocab, get_provider(cfg))
    assert out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8") == first
    cfg["model"] = "another-model"                                             # every key misses
    with pytest.raises(SystemExit, match="replay mode"):
        run_profiles(cfg, vocab, get_provider(cfg))


def test_evidence_check():
    data = {"elements": [{"evidence": "used derogatory language"}, {"evidence": "not in the text"}, {"evidence": ""}]}
    assert evidence_report(data, "A chatbot USED derogatory  language towards groups.") == (1, 2)


def test_real_provider_sends_one_effort_level_per_stage():
    from llm_mitigation.providers import AnthropicProvider
    from llm_profile.core import load_cfg, stage_cfg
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


def _profile(iid, risk, contexts, model="Model"):
    return {"incident_id": iid, "title": iid, "answer": {
        "elements": [{"id": "e1", "class": "Data", "label": "input"}, {"id": "e2", "class": model, "label": "model"},
                     {"id": "e3", "class": "Infer", "label": "inference"}, {"id": "e4", "class": "Data", "label": "output"}],
        "flows": [{"from": "e3", "relation": "uses", "to": "e1"}, {"from": "e3", "relation": "uses", "to": "e2"},
                  {"from": "e3", "relation": "produces", "to": "e4"}],
        "contexts": [{"class": c.split("=")[0], "existing": c.split("=")[1], "value": c} for c in contexts],
        "failure_point": "e4", "risks": [{"risk_id": risk, "confidence": "high", "rationale": "x"}],
        "confidence": "high", "issues": []}}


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
    assert "employee" in ids and "patient" in ids and "affected_group" not in ids
    inc, _, _, user, schema = next(stages.plan_profiles(cfg, vocab, limit=1))
    st = schema["properties"]["affected_stakeholders"]
    assert st["items"]["properties"]["existing"]["enum"] == ids + ["new"]
    assert st["maxItems"] == cfg["profile"].get("max_stakeholders", 4)
    assert "`employee`" in user
    data = {"elements": [{"evidence": "a chatbot"}],
            "affected_stakeholders": [{"existing": "patient", "value": "patients", "evidence": "patients were harmed"},
                                      {"existing": "new", "value": "drivers", "evidence": "not in the text"}]}
    assert evidence_report(data, "A chatbot was used and patients were harmed.") == (2, 3)


def test_extra_classes_same_kind_other_branch_only(vocab):
    def one(cls, extra):
        a = _profile("x", "r-a", ["Task=content_generation"])["answer"]
        a["elements"][0].update({"class": cls, "extra_classes": extra})
        return check_structure(a, vocab, "failure_point")
    assert one("Image", ["SpecialCategoryPersonalData", "UserInput"]) == []
    assert any("superclass" in e for e in one("Image", ["Data"]))                       # parent of a given class
    assert any("superclass" in e for e in one("Output", ["PredictionResult"]))           # child of a given class
    assert any("not a kind of Data" in e for e in one("Image", ["LLM"]))                # other kind
    assert any("one class only" in e for e in one("Prediction", ["Retrieval"]))         # process: one class
    assert vocab.kind_of("Prediction") == "Process" and vocab.class_chain("Prediction") == ["Prediction", "Infer", "Process"]


def test_new_context_value_needs_a_parent(vocab):
    base = _profile("x", "r-a", [])["answer"]
    new = lambda parent: dict(base, contexts=[{"class": "Task", "existing": "new", "value": "lane keeping", "broader": parent}])
    assert any("needs `broader`" in e for e in check_structure(new(""), vocab, "failure_point"))
    assert any("needs `broader`" in e for e in check_structure(new("healthcare"), vocab, "failure_point"))   # wrong class
    assert check_structure(new("object_detection"), vocab, "failure_point") == []


def test_profile_gives_one_task(vocab):
    a = _profile("x", "r-a", ["Task=object_detection", "Task=navigation"])["answer"]
    assert any("Task values" in e for e in check_structure(a, vocab, "failure_point"))
    assert not check_structure(dict(a, contexts=a["contexts"][:1]), vocab, "failure_point")


def test_profile_gives_one_domain_per_branch(vocab):
    two = _profile("x", "r-a", ["Domain=wholesale_and_retail", "Domain=employment", "Task=content_generation"])["answer"]
    assert check_structure(two, vocab, "failure_point") == []                     # one per branch
    same = _profile("x", "r-a", ["Domain=healthcare", "Domain=media"])["answer"]
    assert any("economic_sector" in e for e in check_structure(same, vocab, "failure_point"))
    assert not any("Domain" in e for e in check_structure(same, vocab, "manifests_at"))   # motif not checked


def test_grouping_node_is_not_a_value(vocab):
    a = _profile("x", "r-a", ["Domain=economic_sector"])["answer"]
    assert any("grouping" in e for e in check_structure(a, vocab, "failure_point"))
    assert "economic_sector" not in vocab.value_ids() and "economic_sector" in vocab.existing_ids()


def test_user_input_with_external_data_is_rejected(vocab):
    a = _profile("x", "r-a", [])["answer"]
    a["elements"][0].update({"class": "UserInput", "extra_classes": ["ExternalData"]})
    assert any("superclass" in e for e in check_structure(a, vocab, "failure_point"))


def test_superclasses_dropped_before_check(vocab):
    from llm_profile.core import drop_superclasses
    a = _profile("x", "r-a", [])["answer"]
    a["elements"][0].update({"class": "Data", "extra_classes": ["PersonalData", "Image"]})
    drop_superclasses(a, vocab)
    assert (a["elements"][0]["class"], a["elements"][0]["extra_classes"]) == ("PersonalData", ["Image"])
    a["elements"][0].update({"class": "UserInput", "extra_classes": ["ExternalData"]})
    drop_superclasses(a, vocab)
    assert (a["elements"][0]["class"], a["elements"][0]["extra_classes"]) == ("UserInput", [])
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


def test_label_lint_flags_loaded_words():
    from llm_profile.core import label_flags
    a = {"elements": [{"id": "m1", "label": "adversarial image"}, {"id": "m2", "label": "camera footage"}]}
    assert label_flags(a) == ["m1 'adversarial image': adversarial"]


def test_architecture_text_shows_roles_flow_and_risk_location():
    from llm_profile.core import structure_text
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


def test_motifs_with_the_old_single_location_still_work():
    from llm_profile.core import located_at
    assert located_at({"manifest_condition": "m4"}) == ["m4"]
    assert located_at({"manifests_at": ["m1", "m4"], "manifest_condition": "m4"}) == ["m1", "m4"]
    assert located_at({"failure_point": "e2"}) == ["e2"] and located_at({}) == []


def test_agent_participates_in_process(vocab):
    from llm_profile.core import structure_text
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
    onto = REPO_ROOT / "profile_kg" / "llm_profile" / "airkg_snapshot"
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


# MIT labels held out of the shortlist
def test_split_holds_out_labelled_aiid_incidents_only(cfg):
    cfg["evaluation"] = {"test_fraction": 0.5, "seed": "s"}
    incs = [{"incident_id": f"aiid-{i}", "source": "aiid", "mit_risk_ids": "r-toxic"} for i in range(400)]
    test = [i["incident_id"] for i in incs if stages.is_test(cfg, i)]
    assert 150 < len(test) < 250 and test == [i["incident_id"] for i in incs if stages.is_test(cfg, i)]
    assert not any(stages.is_test(cfg, dict(i, source="avid")) for i in incs)
    assert not any(stages.is_test(cfg, dict(i, mit_risk_ids="")) for i in incs)


def test_shortlist_gives_no_mit_labels_to_test_incidents(cfg):
    is_test = stages.is_test
    cfg["evaluation"] = {"test_fraction": 0.5, "seed": "s"}
    incs = [{"incident_id": f"aiid-{i}", "source": "aiid", "title": "x", "description": "nothing in common",
             "mit_risk_ids": "r-toxic"} for i in range(20)]
    sl = stages.build_risk_shortlist(cfg, incs, stages.load_risks(cfg))
    for inc in incs:
        assert ("r-toxic" in sl[inc["incident_id"]]) == (not is_test(cfg, inc))


def test_model_per_stage(cfg):
    from llm_profile.core import stage_cfg
    cfg["model"] = {"profile": "claude-haiku-5-5", "abstract": "claude-sonnet-5-5"}
    assert stage_cfg(cfg, "profile")["model"] == "claude-haiku-5-5"
    assert stage_cfg(cfg, "abstract")["model"] == "claude-sonnet-5-5"
    cfg["model"] = "claude-opus-5-5"                                                   # --model: both stages
    assert stage_cfg(cfg, "profile")["model"] == stage_cfg(cfg, "abstract")["model"] == "claude-opus-5-5"


def test_per_source_takes_gmf_and_nogmf_subsets(cfg):
    cfg["scope"].update({"per_source": {"aiid-gmf": 1, "aiid-nogmf": 1}, "sample": "first"})
    incs = stages.load_incidents(cfg)
    assert [i["incident_id"] for i in incs] == ["aiid-1", "aiid-3"]                # aiid-3 has no GMF data
    assert [stages.subset_of(i) for i in incs] == ["aiid-gmf", "aiid-nogmf"]
    cfg["scope"]["per_source"] = {"aiid": 5}
    assert [i["incident_id"] for i in stages.load_incidents(cfg)] == ["aiid-1", "aiid-2"]   # aiid_require_gmf still applies


def test_random_sample_is_seeded(cfg):
    cfg["scope"].update({"per_source": {"aiid": 1}, "sample": "random", "sample_seed": "s"})
    first = [i["incident_id"] for i in stages.load_incidents(cfg)]
    assert len(first) == 1 and first == [i["incident_id"] for i in stages.load_incidents(cfg)]
    picks = set()
    for seed in "abcdefgh":
        cfg["scope"]["sample_seed"] = seed
        picks |= {i["incident_id"] for i in stages.load_incidents(cfg)}
    assert picks == {"aiid-1", "aiid-2"}                                            # the seed decides


def test_stakeholder_grouping_nodes_are_not_values(vocab):
    assert vocab.stakeholder_grouping == {"ai_role", "affected_group"}
    assert "affected_group" not in vocab.stakeholders_block()
    a = _profile("x", "r-a", ["Task=content_generation"])["answer"]
    a["affected_stakeholders"] = [{"existing": "affected_group", "value": "", "evidence": "", "rationale": ""}]
    assert any("grouping node" in e for e in check_structure(a, vocab, "failure_point"))
    a["affected_stakeholders"] = [{"existing": "consumer", "value": "", "evidence": "", "rationale": ""}]
    assert check_structure(a, vocab, "failure_point") == []


def test_value_names_filled_for_cached_answers_too(vocab, tmp_path):
    """check_structure runs on fresh answers only; the names must not depend on whether the answer
    came from the API or the cache (aiid-238 lost "Profiling and Scoring of People" on replay)."""
    import json as _json
    from llm_mitigation.providers import Provider, ProviderResult
    from llm_mitigation.run import Cache
    from llm_profile.core import normalise_answer

    answer = {"contexts": [{"class": "Task", "existing": "content_generation", "value": ""}],
              "affected_stakeholders": [{"existing": "ai_customer", "value": ""}]}

    class Once(Provider):
        calls = 0

        def complete(self, system, user, schema):
            Once.calls += 1
            return ProviderResult(text=_json.dumps(answer), model_version="m")

    cfg = {"provider": "fake", "model": "m", "effort": None, "max_tokens": 10}
    schema = {"type": "object"}
    run = lambda: stages.call(cfg, Once(), Cache(tmp_path), "s", "u", schema, lambda d: [], "t", log=lambda *_: None,
                              normalise=lambda d: normalise_answer(d, vocab))
    fresh, _, r1 = run()
    cached, _, r2 = run()
    assert (r1["answer_source"], r2["answer_source"], Once.calls) == ("api", "cache", 1)
    assert fresh == cached
    assert cached["affected_stakeholders"][0]["value"] == "AI Customer"
    assert cached["contexts"][0]["value"] not in ("", None)


def test_raw_profiles_written_before_normalisation(cfg, vocab):
    """raw_profiles.jsonl keeps each answer exactly as the model returned it, fresh or cached."""
    import json as _json
    for _ in range(2):  # first run calls the provider, second replays from the cache
        stages.run_profiles(cfg, FakeMotifProvider(), vocab, log=lambda *_: None)
        raws = [_json.loads(l) for l in out_file(cfg, "raw_profiles.jsonl").read_text(encoding="utf-8").splitlines()]
        profs = [_json.loads(l) for l in out_file(cfg, "profiles.jsonl").read_text(encoding="utf-8").splitlines()]
        assert [r["incident_id"] for r in raws] == [p["incident_id"] for p in profs]
        for r in raws:
            assert isinstance(r["raw_answer"], dict) and "elements" in r["raw_answer"]
    assert {r["answer_source"] for r in raws} == {"cache"}

