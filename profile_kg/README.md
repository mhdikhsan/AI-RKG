# profile_kg: the pipeline of AIRISP-KG

From incident reports to AIRISP-KG and its SHACL shapes. Commands, inputs and settings of each step: [docs/kg_construction.md](docs/kg_construction.md).

| Step | What | Where |
| --- | --- | --- |
| 1a, 1b | risk shortlist; three descriptions of each incident by a language model | `llm_profile/` |
| 1c | integration of the three descriptions; human and AI agents | `integrate_runs.py`, `classify_agents.py` |
| 1d | alignment to AIRISP | `retype.py`, `vocab_airisp.py`, `crosswalk/` |
| 2 | pattern mining | `grouping/`, `airisp_grouping.py`, `pattern_shapes.py`, `pattern_render.py` |
| 3 | RDF, shapes, the KG | `flatten.py`, `map.py`, `mappings/`, `build_kg.py` |
| 4 | choice of the shapes to run | `select_shapes.py`, `shapes_page/` |

The results are in [release/](release/README.md). To use them you do not need to run anything here; see [Using the graph](../docs/using-the-graph.md).

The ontology is `ontology/new_design/` (paths in `airisp_files.py`). Steps 1a to 1c use its predecessor AIRKG (`llm_profile/airkg_snapshot/`); step 1d translates to AIRISP.

## Install

From the repository root:

```sh
.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation -e profile_kg/llm_profile
```

Set the API key in the environment or in a git-ignored `.env`. Only step 1 calls language models.

[llm_mitigation](llm_mitigation/README.md) proposes links between mitigations and risks. It is on hold, but `llm_profile` uses its provider and cache code.
