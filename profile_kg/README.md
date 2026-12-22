# profile_kg: the pipeline of AIRISP-KG

Everything that builds the KG of the paper is in this folder, from the incident reports to the release files
(`release/`). Only step 0, the risk entries of the catalogues, comes from the website's pipeline (`scripts/`,
`make all`). Step numbers as in [docs/kg_construction.md](docs/kg_construction.md):

| Step | What | Where |
|---|---|---|
| 1a, 1b | Risk shortlist; descriptions of the incidents by a language model (three runs) | `llm_profile/` (the `llm-profile` command, profile stage) |
| 1c | Integration of the three runs, agent kinds | `integrate_runs.py`, `classify_agents.py` |
| 1d | Alignment to AIRISP | `retype.py`, `vocab_airisp.py`, `crosswalk/` |
| 2 | Pattern mining | `grouping/` (whole-system grouping: `whole_system.py`, `graph_pattern.py`, `signature.py`, `application.py`), `airisp_grouping.py`, `pattern_shapes.py`, `pattern_render.py` |
| 3, 3b | RDF, shapes, the KG | `flatten.py`, `map.py`, `mappings/`, `pattern_shapes.py --all`, `build_kg.py`; release in `release/` |
| 4 | Choosing shapes to run | `select_shapes.py`, `shapes_page/` |

The ontology is the repository's `ontology/` (AIRISP in `ontology/new_design/`, paths in `airisp_files.py`).
Steps 1a to 1c use the older vocabulary of the runs, the AIRKG snapshot in `llm_profile/airkg_snapshot/`; step 1d turns it into AIRISP.

## Language-model tools

| Tool | Proposes | State |
|---|---|---|
| [llm_profile](llm_profile/README.md) | descriptions of incidents (profile stage, step 1) | used for AIRISP-KG |
| [llm_mitigation](llm_mitigation/README.md) | `mitigates` links between controls and risks | on hold; `llm_profile` uses its provider and cache code |

- The ontology is given to the model as a fixed schema; answers are validated against a JSON schema.
- Answers are cached by prompt, model and settings; `--dry-run`, `estimate` and `--replay` make no API calls.
- Providers: `anthropic`, `openai` (also OpenAI-compatible servers) or `claude-code`, set in the config.

Install from the repository root: `.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation -e profile_kg/llm_profile`.
Set the API key in the environment or a git-ignored `.env`.

## Steps

[docs/kg_construction.md](docs/kg_construction.md) lists every step of the KG construction as the paper describes
it (catalogues, shortlist, three profile runs, integration, alignment to AIRISP, pattern mining, RDF and shapes,
shape selection), with the command, inputs, outputs and settings of each, and where paper and code differ.

## Design subset `data/subset_v1/`

31 incidents (18 AIID without GMF, 3 AIID with GMF, 10 AVID; tiers A 18, B 7, C 5, single 1), covering all 52
features (sources, tiers, anchors, markers, AI agents, new context values, risk chains, missing failure points…)
and three whole architecture patterns (AR-218, AR-197, AR-134) with all their explicit incidents.
Files: `profiles.jsonl`, `agent_kinds.csv`, `selection.csv` (why each incident is in), `systems.csv` and
`groups.csv` (the 77 patterns these incidents define explicitly), `risks.csv` (46 risks), `MANIFEST.json`.

## Open design decisions

1. Incident node: decided (draft) — `AIIncident` ⊑ `AISystemCase`, see the AIRISP section below.
2. Incident-risk link: decided (draft) — a `RiskFinding` per case and risk, with confidence (no status: the case type says how it is known).
3. Failure point and stakeholders: decided (draft) — `manifestsAt` and `affects` on the finding.
4. AIAgent: decided (draft) — `AIAgent` ⊑ `Agent` in the extension.
5. New context values: none in the re-typed profiles (existing values only); gaps listed for upstream.
6. Provenance (models, prompt, tier, judge) and licences (AIID CC BY-SA 4.0, AVID MIT).

## Ontology crosswalk (draft)

`crosswalk/airkg_to_airisp_draft.csv`: every class, property and context value that differs between the AIRKG
ontology the profiles were made with (`ontology/new_design/airkg.ttl` + `contexts.ttl` on this branch) and the
upstream AIRISP ontology (`origin/main`, `airisp.ttl` + `contexts.ttl`, 17 Dec 2026). Columns: `kind`, `change`
(removed, type_changed, parent_changed, added), `old_id`, `old_type`, `new_type`, `uses` (in the integrated
profiles), `proposed_new_id`, `mapping` (SKOS-style: exactMatch, closeMatch, broadMatch = the proposal is broader,
noMatch, unknown), `confidence`, `note`, `old_definition`, and the empty `decision` and `decided_by` to fill in.
The proposals are guesses from the definitions; upstream has no explicit mapping.

## AIRISP

profile_kg uses the repository's AIRISP in `ontology/new_design/` (paths in `airisp_files.py`). Since PR #13
(2026-12-18) it has everything profile_kg needs, so there is no local copy, patch or extension any more:

- Capability and Stakeholder are ApplicationContexts, `hasCapability` and `hasStakeholder` are `hasContext`
  properties, and the inference kinds ContentGeneration, Prediction, Planning, Ranking, Guardrail ⊑ Infer.
- Cases: `AISystemCase` with `AIIncident` (AIID), `AISystemAssessment` (AVID) and `AISystemDesign`, each
  `concerns` one `AISystem`. `RiskFinding` per case and risk, with `manifestsAt`, `affects`, `confidence`,
  `addressedBy`. RiskPattern statistics (`support`, `explicitSupport`, `share`, `lift`). The classes behind the
  grouping markers (GenerativeModel, PretrainedModel, ConfidentialData, ToolInvocation, Retrieval, AIAgent).
- `example-cases.ttl`: aiid-1014 (incident), AVID-2026-R0622 (assessment), the pattern CO-271 and a design it is
  applied to. `validate_example.py` validates it and prints the patterns AIRISP's PatternDetectionShape finds.
- `airisp-beam-alignment.ttl`: AIRISP's element model is BEAM core 0.1.0's (snapshot in `ontology/beam/`,
  used by `validate_example.py`).

The re-typing run of 17 Dec (step 1d) used the earlier snapshot (commit 2448d9e) with local patches and
extension, which said the same in substance; `vocab/` keeps the vocabulary of that run. Switching to the merged
ontology left cases, patterns and shapes byte-identical.

## Profiles to RDF (deterministic: flatten + RML)

```
.venv/bin/python -I profile_kg/flatten.py [--subset]   # profiles -> CSV tables (no model calls)
.venv/bin/python -I profile_kg/map.py [--subset]       # tables -> RDF with RML (Morph-KGC), then SHACL
```

- Input: `staging/profiles/integrated_20261217_airisp/` (profiles, agent kinds), `staging/incidents/incidents.csv`
  (date, licence), `staging/risks/risks.csv` (risk IRIs of the existing KG).
- `flatten.py` makes every IRI and applies every rule; `mappings/profiles.rml.ttl` only says which column
  becomes which triple, in the style of the repo's `mappings/`. Element types reuse `airisp_grouping.prepare`,
  so the RDF classes are the grouping's markers.
- Output in `data/rdf_{subset,all}/`: `tables/*.csv`, `cases.nt` (sorted, byte-identical between runs),
  `cases.ttl`, `validation.txt`; `tables/skipped.csv` lists profiles that describe no AI system.
- All 2,501 profiles: 2,497 cases (4 skipped), 185,961 triples, SHACL conforms (AIRISP + patches + extension).
- Choices for now: IRI base `https://w3id.org/airisp/data/` (placeholder); risks use the existing KG's risk
  IRIs; stakeholders are stated per incident and copied to each finding; element labels and evidence quotes
  are included, rationales are not; a Task is given to a step (beam:perform) only when the workflow has one
  inference step; AVID's url (the test tool) is not used as the case's source.

## Risk patterns as SHACL shapes

`pattern_shapes.py --all` writes the RiskPattern layer and one shape per pattern and risk, and `select_shapes.py` chooses shapes by the patterns' statistics (see docs/system_to_shacl.md, section 6). `pattern_shapes.py --pattern=CO-265 --risk=atlas-nonconsensual-use --check` compiles one pattern and risk into a
SHACL-SPARQL shape (sh:Warning on AISystem) that warns any system containing the pattern, and names where the
risk would manifest. [docs/system_to_shacl.md](docs/system_to_shacl.md) gives the rules from each component of
a system description to the general pattern and to SHACL, a worked example (aiid-1014), and the checks.
