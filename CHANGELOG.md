# Changelog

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
