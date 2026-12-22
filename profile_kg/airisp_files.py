"""Where profile_kg finds AIRISP: the repository's ontology (ontology/new_design/, since PR #13 with the case and
finding terms), not a copy. One place for every script."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AIRISP = ROOT / "ontology/new_design"
ONTOLOGY = [AIRISP / "airisp.ttl", AIRISP / "contexts.ttl"]     # the terms and the context values
SHAPES = AIRISP / "shapes.ttl"                                  # integrity shapes and PatternDetectionShape
BEAM_ALIGNMENT = AIRISP / "airisp-beam-alignment.ttl"
EXAMPLE_CASES = AIRISP / "example-cases.ttl"
BEAM_CORE = ROOT / "profile_kg/ontology/beam/core.ttl"          # BEAM core 0.1.0 snapshot (alignment checks only)
