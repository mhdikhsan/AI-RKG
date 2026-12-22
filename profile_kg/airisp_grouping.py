"""Prepare AIRISP-typed profiles for whole-system grouping (docs/grouping_redesign.md, section 9a).

The grouping code (profile_kg/llm_motif/llm_motif/whole_system.py) is unchanged; this module gives it
- the AIRISP vocabulary (ontology/new_design/, profile_kg/vocab_airisp.py);
- the AIRISP marker settings: the personal-data chain PersonalData > SensitivePersonalData >
  SpecialCategoryPersonalData (most specific marker only, with subsumption in containment);
- the derived markers, added to each element's extra classes:
  GenerativeModel  an LLM (marker alias), or a model used by an Infer that produces data in a profile
                   with a generation Task or Capability;
  PretrainedModel, ToolInvocation, Retrieval, ConfidentialData
                   from the element's old AIRKG classes (airkg_classes; SystemPrompt and Credential
                   give ConfidentialData), since AIRISP has no such classes;
  AIAgent          from agent_kinds.csv, as for the AIRKG profiles (added by the run script);
- the inference kind: ContentGeneration, Prediction, Planning, Ranking and Guardrail are subclasses of Infer
  (local patch P3); an Infer element gets its kind back from its old AIRKG class, and the kind is a marker
  (Infer[ContentGeneration]), so a pattern with a plain Infer still matches every kind;
- Capability as an application context dimension (a local patch makes it an ApplicationContext):
  the profile's capabilities become contexts of class Capability.

prepare() returns a copy; the frozen profiles are not changed.
"""
from __future__ import annotations

import copy

from llm_motif.application import DIMENSIONS as AIRKG_DIMENSIONS

SETTINGS = {
    "anchors": ["Train", "Engineer", "Generate", "Infer", "Transform", "Process", "Model", "Agent", "Data"],
    "markers": ["ContentGeneration", "Prediction", "Planning", "Ranking", "Guardrail", "SpecialCategoryPersonalData", "SensitivePersonalData", "PersonalData", "ConfidentialData",
                "GenerativeModel", "PretrainedModel", "AIAgent", "ToolInvocation", "Retrieval"],
    "marker_aliases": {"LLM": "GenerativeModel"},
    "marker_parents": {"SpecialCategoryPersonalData": "SensitivePersonalData",
                       "SensitivePersonalData": "PersonalData"},
    "max_share": 0.3,
}
DIMENSIONS = [*AIRKG_DIMENSIONS, "Capability"]

INFER_KINDS = ["ContentGeneration", "Prediction", "Planning", "Ranking", "Guardrail"]
FROM_OLD = {"PretrainedModel": "PretrainedModel", "ToolInvocation": "ToolInvocation", "Retrieval": "Retrieval",
            "SystemPrompt": "ConfidentialData", "Credential": "ConfidentialData"}
GENERATION_CAPABILITIES = {"content_generation", "natural_language_generation", "image_generation",
                           "video_generation", "audio_generation"}


def vocab():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from vocab_airisp import load
    return load().v


def generative_context(answer: dict) -> bool:
    task = any(c["class"] == "Task" and c["existing"].startswith("generation_") for c in answer.get("contexts") or [])
    return task or any(c["value"] in GENERATION_CAPABILITIES for c in answer.get("capabilities") or [])


def prepare(profile: dict, model_classes: set[str]) -> dict:
    """A copy of the profile with derived markers as extra classes and capabilities as contexts.
    model_classes: the AIRISP classes under Model (Model included)."""
    p = copy.deepcopy(profile)
    a = p["answer"]
    els = {e["id"]: e for e in a["elements"]}
    gen = generative_context(a)
    infer_out = {f["from"] for f in a["flows"] if f["relation"] == "produces"
                 and els.get(f["from"], {}).get("class") == "Infer"
                 and els.get(f["to"], {}).get("class") not in model_classes}
    models_used = {f["to"] for f in a["flows"] if f["relation"] == "uses" and f["from"] in infer_out}
    for e in a["elements"]:
        extra = list(e.get("extra_classes") or [])
        kinds = [k for k in INFER_KINDS if k in (e.get("airkg_classes") or [])]
        if e["class"] == "Infer" and kinds:  # the old inference kind, now a subclass of Infer (patch P3)
            e["class"], extra = kinds[0], [*extra, *kinds[1:]]
        for old in e.get("airkg_classes") or []:
            if old in FROM_OLD and FROM_OLD[old] not in extra:
                extra.append(FROM_OLD[old])
        if gen and e["class"] in model_classes and e["id"] in models_used and "GenerativeModel" not in extra:
            extra.append("GenerativeModel")
        e["extra_classes"] = extra
    a["contexts"] = [*(a.get("contexts") or []),
                     *({"class": "Capability", "existing": c["value"], "value": c["value"], "broader": ""}
                       for c in a.get("capabilities") or [])]
    return p
