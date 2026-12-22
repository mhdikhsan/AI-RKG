import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import airisp_grouping as ag  # noqa: E402

MODELS = {"Model", "LLM", "NeuralNetwork", "StatisticalModel", "SemanticModel", "TrainedModel"}


def _profile(contexts=(), capabilities=(), model_old=("Model",), extra_model=None):
    els = [{"id": "e1", "class": "Infer", "airkg_classes": ["ContentGeneration"]},
           {"id": "e2", "class": "Model", "airkg_classes": list(model_old)},
           {"id": "e3", "class": "InputData", "airkg_classes": ["UserInput"]},
           {"id": "e4", "class": "Output", "airkg_classes": ["GeneratedContent"]},
           {"id": "e5", "class": "Transform", "airkg_classes": ["ToolInvocation"]},
           {"id": "e6", "class": "Data", "airkg_classes": ["SystemPrompt"]}]
    if extra_model:
        els.append({"id": "e7", "class": "Model", "airkg_classes": ["Model"]})
    flows = [{"from": "e1", "relation": "uses", "to": "e2"}, {"from": "e1", "relation": "uses", "to": "e3"},
             {"from": "e1", "relation": "produces", "to": "e4"}, {"from": "e5", "relation": "uses", "to": "e4"}]
    if extra_model:
        flows.append({"from": "e5", "relation": "uses", "to": "e7"})
    return {"incident_id": "x", "answer": {"elements": els, "flows": flows, "contexts": list(contexts),
                                          "capabilities": list(capabilities)}}


def _extra(p, i):
    return next(e for e in p["answer"]["elements"] if e["id"] == i)["extra_classes"]


def test_markers_from_old_classes_and_source_unchanged():
    src = _profile()
    p = ag.prepare(src, MODELS)
    assert _extra(p, "e5") == ["ToolInvocation"] and _extra(p, "e6") == ["ConfidentialData"]
    assert "extra_classes" not in src["answer"]["elements"][0]


def test_generative_model_needs_a_generation_context_and_an_infer_producing_data():
    assert "GenerativeModel" not in _extra(ag.prepare(_profile(), MODELS), "e2")
    by_task = ag.prepare(_profile(contexts=[{"class": "Task", "existing": "generation_creation_unstructured_text"}]), MODELS)
    by_cap = ag.prepare(_profile(capabilities=[{"value": "image_generation"}], extra_model=True), MODELS)
    assert "GenerativeModel" in _extra(by_task, "e2") and "GenerativeModel" in _extra(by_cap, "e2")
    assert "GenerativeModel" not in _extra(by_cap, "e7")  # used by a Transform, not an Infer


def test_capabilities_become_contexts():
    p = ag.prepare(_profile(capabilities=[{"value": "face_recognition"}]), MODELS)
    assert {"class": "Capability", "existing": "face_recognition", "value": "face_recognition", "broader": ""} in p["answer"]["contexts"]
    assert "Capability" in ag.DIMENSIONS
