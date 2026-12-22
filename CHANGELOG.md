# Changelog

## Unreleased - 2026-12-22

One folder for the pipeline of the KG of the paper.

- `extractor/llm_motif/` is now `profile_kg/llm_profile/` (command `llm-profile`, before: `llm-motif`; no nested package folder) and `extractor/llm_mitigation/` is `profile_kg/llm_mitigation/`; `extractor/` is gone. Reinstall: `pip uninstall llm-motif`, then `pip install -e profile_kg/llm_mitigation -e profile_kg/llm_profile`. Move local `cache_*` and `output_*` folders from `extractor/llm_motif/` to `profile_kg/llm_profile/`.
- `config.yaml` and `config_rerun.yaml` removed; the default is `config_prompt_v2.yaml`, and `config_prompt_v2_cc.yaml` for `classify_agents.py`.
- BEAM core and the yearbook design example moved from `profile_kg/ontology/` to `ontology/beam/` and `ontology/examples/`; all ontology files are in `ontology/`.
- `llm_profile` has the profile stage only (`llm-profile run --stage profile`, `estimate`, `--dry-run`); the motif stages (group, abstract, check, evaluate, review, apply) are removed. The prompts of the profile stage are unchanged.
- Leftovers of the motif stages removed from `llm_profile`: `prompts/abstract_motif.md`, `airkg_snapshot/example.ttl` and the motif settings in the four configs. The recorded prompt hash changes to `489e8de4a6c2…`; prompts and cache keys do not change.
- The whole-system grouping of the paper moved from `llm_motif` to `profile_kg/grouping/`.
- The 99 patterns of the earlier extraction are removed from `build/airisp-core-kg.ttl` (70,211 to 11,051 triples), with `staging/patterns/` and their reports; they stay in the tag `legacy-llm-motif-refactor`. The website is unchanged: it already showed the 12,064 patterns of the paper.
- `queries/cq01`–`cq08` and `cq10` now run on the KG of the paper; `cq09` is in `queries/catalogue/` and runs on the catalogue graph. `coverage` and `report` count the patterns of the paper.
- `validate`: statements with `xsd:date` are left out of the OWL check, because HermiT stops on this datatype.
- The tags `paper-extraction-2026-12-17` and `kg-release-2026-12-18` keep the old paths. The supplemental page reads the three prompts from the tag `paper-extraction-2026-12-17`.

## Unreleased - 2026-12-15

Rename from AIRISM to AIRISP (AI Risk Pattern).

- Ontology AIRISP, knowledge graph AIRISP-KG. Namespace of classes and properties `https://w3id.org/airisp#` with prefix `airisp:` (before: `https://w3id.org/airism#`, prefix `ak:` or the empty prefix). Data under `https://w3id.org/airisp/`.
- Files renamed: `ontology/new_design/airisp.ttl`, `build/airisp-core-kg.ttl`, `build/airisp-core-kg.nt`.
- Local names of classes, properties, shapes and identifiers are unchanged.
- The files in `build/` and `staging/` were renamed by text replacement, not by a new build. The prompt files and the answer cache of the run of 2026-12-13 are unchanged, so the prompts still say AIRISM.
- The entries below keep the names that were in use at their time.

## 0.3.0 - 2026-12-11

Risk motifs from a full run, persistent identifiers, and a deployable website.

- All identifiers moved from the placeholder `http://example.org/airkg` to `https://w3id.org/airism`.
- 27 accepted risk motifs with the 180 AI systems they were derived from (`staging/motifs/`).
- `llm_motif`: two checking stages by a second language model (extracted systems, candidate motifs), a blind audit by people, and an evaluation on held-out incidents.
- `llm_motif`: an unclear application context, further risk or failure point is removed from a system; an unclear element, flow or main risk is kept and marked.
- `llm_motif`: the evaluation now uses the same motif definitions as the graph (extra element classes were dropped before).
- The website offers the ontology and graph files for download.
- New `deploy/`: container for the website with content negotiation, and a draft for the w3id.org registration.
- New documentation in `docs/`.

## 0.2.0 - 2026-11-24

Moved the pipeline to the new ontology (`ontology/new_design/`).

- Removed: AI system module and its queries, role reuse and grounding, authored-vs-imported report, pattern-coverage report, old `shapes/` folder.
- Added 156 curated mitigation links as `ak:mitigates` (`build/manual_mitigation_links.nt`).
- Added AI Incident Database and AI Vulnerability Database snapshots (`staging/incidents.csv`).
- `validate` now reads the shapes file from the config and writes risk-motif detections to `build/reports/motif_detections.csv`. New `coverage` report.
- Added `extractor/` with `llm_mitigation` and `llm_motif` (LLM proposals, human review).

## 0.1.0 - 2026-11-17

First version of the pipeline.

- Fetches IBM AI Atlas Nexus (pinned commit), DPV and BEAM; checksums in `sources/manifest.json`.
- Imports 133 risks (IBM 99, MIT 24, OWASP LLM Top 10 10), 108 crosswalks and 831 MIT mitigation controls via RML (Morph-KGC).
- Merges into `build/airkg-core-kg.ttl`; validates with HermiT and SHACL.
- Reports and a static site with one page per entry.
- Added `llm_mitigation/` .
