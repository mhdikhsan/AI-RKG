# Changelog

## Unreleased

- The pipeline of AIRISP-KG is in one folder, `profile_kg/`; `extractor/` is gone.
- `llm-motif` is now `llm-profile` and has the profile stage only. To update an installation: `pip uninstall llm-motif`, then `pip install -e profile_kg/llm_mitigation -e profile_kg/llm_profile`; move local `cache_*` and `output_*` folders to `profile_kg/llm_profile/`.
- `config.yaml` and `config_rerun.yaml` removed; the default is `config_prompt_v2.yaml`.
- `build/airisp-core-kg.ttl` holds the catalog entries only; the risk patterns are in AIRISP-KG. The patterns of the earlier extraction are in the tag `legacy-llm-motif-refactor`.
- `queries/cq01` to `cq08` and `cq10` run on AIRISP-KG, `catalogue/cq09` on the catalog graph.
- BEAM core is in `ontology/beam/`, example designs in `ontology/examples/`.
- AIRISM is renamed to AIRISP: namespace `https://w3id.org/airisp#`, prefix `airisp:`. Local names are unchanged.

## 0.3.0 - 2026-12-11

- Identifiers moved from `http://example.org/airkg` to `https://w3id.org/airism`.
- The website offers the ontology and graph files for download.
- `deploy/`: container for the website with content negotiation, and the w3id.org registration.
- Documentation in `docs/`.

## 0.2.0 - 2026-11-24

- The pipeline uses the new ontology (`ontology/new_design/`).
- Curated mitigation links and the snapshots of the AI Incident Database and the AI Vulnerability Database added.
- `coverage` report added; `validate` reads the shapes file from the config.

## 0.1.0 - 2026-11-17

- First version: risks, crosswalks and mitigation controls from IBM AI Atlas Nexus, mapped with RML, validated with HermiT and SHACL, shown on a static website.
