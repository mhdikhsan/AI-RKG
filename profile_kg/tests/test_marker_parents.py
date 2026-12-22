"""Opt-in marker parents in the signer (AIRISP personal-data chain, docs/grouping_redesign.md 9a)."""
from types import SimpleNamespace

import sys
from pathlib import Path

import pytest
from rdflib import RDFS, Graph, URIRef

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

from grouping import signature  # noqa: E402
from grouping.graph_pattern import Graph as PGraph, embeds  # noqa: E402
from grouping.signature import Signer, _general  # noqa: E402

NS = "https://example.org/x#"


def _vocab(edges):
    g = Graph()
    for a, b in edges:
        g.add((URIRef(NS + a), RDFS.subClassOf, URIRef(NS + b)))
    onto = SimpleNamespace(g=g, iri=lambda c: URIRef(NS + c), local=lambda x: str(x).split("#")[-1])
    return SimpleNamespace(onto=onto, element_classes=sorted({c for e in edges for c in e}))


CHAIN = [("SpecialCategoryPersonalData", "SensitivePersonalData"), ("SensitivePersonalData", "PersonalData"),
         ("PersonalData", "Data"), ("LLM", "Model")]
SETTINGS = {"markers": ["SpecialCategoryPersonalData", "SensitivePersonalData", "PersonalData", "GenerativeModel"],
            "marker_aliases": {"LLM": "GenerativeModel"},
            "marker_parents": {"SpecialCategoryPersonalData": "SensitivePersonalData",
                               "SensitivePersonalData": "PersonalData"}}


@pytest.fixture(autouse=True)
def _reset():
    yield
    signature.MARKER_PARENTS.clear()


def test_without_marker_parents_labels_and_generalisation_are_unchanged():
    s = Signer(_vocab(CHAIN), {"markers": ["SpecialCategoryPersonalData", "SensitivePersonalData", "PersonalData"]})
    assert s.label(["SpecialCategoryPersonalData"]) == "Data[SpecialCategoryPersonalData,SensitivePersonalData,PersonalData]"
    assert _general("Data[PersonalData]") == ["Data", "Data[PersonalData]"]


def test_label_keeps_only_the_most_specific_marker_of_a_chain():
    s = Signer(_vocab(CHAIN), SETTINGS)
    assert s.label(["SpecialCategoryPersonalData"]) == "Data[SpecialCategoryPersonalData]"
    assert s.label(["SensitivePersonalData"]) == "Data[SensitivePersonalData]"
    assert s.label(["PersonalData"]) == "Data[PersonalData]"
    assert s.label(["LLM"]) == "Model[GenerativeModel]"


def test_broader_marker_matches_a_more_specific_one():
    Signer(_vocab(CHAIN), SETTINGS)
    gen = _general("Data[SpecialCategoryPersonalData]")
    assert set(gen) == {"Data[SpecialCategoryPersonalData]", "Data[SensitivePersonalData]", "Data[PersonalData]", "Data"}
    assert "Data[SpecialCategoryPersonalData]" not in _general("Data[PersonalData]")


def test_subsumption_in_containment():
    Signer(_vocab(CHAIN), SETTINGS)
    pattern = PGraph(["Infer", "Data[PersonalData]"], {(0, "uses", 1)})
    special = PGraph(["Infer", "Data[SpecialCategoryPersonalData]", "Model"], {(0, "uses", 1), (0, "uses", 2)})
    assert embeds(pattern, special) is not None
    assert embeds(PGraph(["Infer", "Data[SensitivePersonalData]"], {(0, "uses", 1)}),
                  PGraph(["Infer", "Data[PersonalData]"], {(0, "uses", 1)})) is None
