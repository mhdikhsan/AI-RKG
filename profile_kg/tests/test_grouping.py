import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]


def test_merge_twins_collapses_same_type_inputs():
    from grouping.graph_pattern import Graph, canon, merge_twins
    # Infer(2) uses two Data[PersonalData] inputs (0, 1) and a Model (3), produces Data (4)
    two = Graph(["Data[PersonalData]", "Data[PersonalData]", "Infer", "Model", "Data"],
                {(2, "uses", 0), (2, "uses", 1), (2, "uses", 3), (2, "produces", 4)})
    one = Graph(["Data[PersonalData]", "Infer", "Model", "Data"], {(1, "uses", 0), (1, "uses", 2), (1, "produces", 3)})
    m = merge_twins(two)
    assert canon(m.labels, m.edges) == canon(one.labels, one.edges)
    # different labels, or inputs of different steps, are not twins
    mixed = Graph(["Data[PersonalData]", "Data", "Infer", "Model", "Data"],
                  {(2, "uses", 0), (2, "uses", 1), (2, "uses", 3), (2, "produces", 4)})
    assert len(merge_twins(mixed).labels) == 5
