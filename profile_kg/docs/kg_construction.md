# KG construction: the steps and the code

The construction of AIRISP-KG as the paper describes it (section "KG Construction", `latex/airisp-kgc.tex`,
kept outside git), step by step, with the script, command, inputs, outputs and settings behind each step.
Numbers were checked against the data on 2026-12-18. Commands run from the repo root.

| Step | What | Code | Model |
|---|---|---|---|
| 0 | Risk entries, mitigations and mappings from the catalogues | `make all` (`scripts/`, `mappings/*.rml.ttl`) | none |
| 1 | System description | | |
| 1a | Risk shortlist per record | `profile_kg/llm_profile` (`stages.build_risk_shortlist`) | none |
| 1b | Description, three runs | `llm-profile run --stage profile` | Haiku 5.5 |
| 1c | Integration of the three runs (+ agent kinds) | `profile_kg/integrate_runs.py`, `classify_agents.py` | Sonnet 5.5 judge, Haiku 5.5 |
| 1d | Alignment to the AIRISP release | `profile_kg/retype.py` | Haiku 5.5 |
| 2 | Pattern mining | `profile_kg/pattern_shapes.py` (`grouping`, `pattern_render.export_data`) | none |
| 3 | RDF and shapes | `profile_kg/flatten.py`, `map.py`, `pattern_shapes.py --all` | none |
| 3b | The KG: ontology layer + cases + patterns in one graph | `profile_kg/build_kg.py` | none |
| 4 | Choosing shapes to run | `profile_kg/select_shapes.py`, `profile_kg/shapes_page/` | none |

Only step 1 calls models (1b to 1d), and every answer is cached (see Reproducibility); steps 0 and 2 to 4 are
deterministic. Step 1 is one step in the paper ("System description"); its parts are separate here because each
has its own code.

## 0. Risk entries from the catalogues

```
make all          # = .venv/bin/python -m scripts.run all: fetch stage map merge validate coverage report site
```

- `fetch`: pinned snapshots of AI Atlas Nexus (IBM AI Risk Atlas, MIT AI Risk Repository, OWASP Top 10 for LLM
  Applications and the SSSOM mappings between them), AIID, AVID and DPV, recorded in `sources/manifest.json`.
- `stage`: tables in `staging/` (`risks/risks.csv`, `crosswalks/crosswalks.csv`, `mitigations/`,
  `incidents/incidents.csv`), summary in `staging/stage_summary.json`.
- `map`: RML (`mappings/risks.rml.ttl`, `mitigations.rml.ttl`, `crosswalks.rml.ttl`, ...): each risk entry a Risk,
  each MIT control a Technical or Organisational Mitigation, each kept SSSOM row a match between two risks.
- `merge`, `validate`, `report`: `build/`, with `build/reports/` (validation, statistics).
- Release used by the paper: sources fetched 2026-12-16; 133 risks, 108 mappings (of 341 raw rows; negated,
  causal-facet and duplicate rows excluded), 831 mitigation controls. Validation: 0 errors, 0 warnings.

## 1. System description

### 1a. Risk shortlist

Part of the profile stage (`profile_kg/llm_profile/stages.py`, `build_risk_shortlist`), settings in
`profile_kg/llm_profile/config_prompt_v2.yaml`, `shortlist:`

- TF-IDF (`llm_mitigation.shortlist.TfIdf`) ranks the IBM and OWASP risks against the record text; the prompt shows
  the best `k_risks: 20` with their descriptions.
- MIT (`mit_guidance: true`): the record's own MIT classification where AIID gives one
  (`always_include_aiid_mit: true`), otherwise the best `mit_k: 10` MIT risks.
- Scope (`scope:`): AIID records with a GMF or without (all), AVID records of the classes ATLAS Case Study,
  Third-party Report and LLM Evaluation. In scope: 1,834 AIID + 668 AVID = 2,502 records (AVID-2025-R0001 has no
  record class and is out of scope).

### 1b. Description (three runs)

```
cd profile_kg/llm_profile
llm-profile --config config_prompt_v2.yaml    run --stage profile    # run 1
llm-profile --config config_prompt_v2_r2.yaml run --stage profile    # run 2
llm-profile --config config_prompt_v2_r3.yaml run --stage profile    # run 3
```

- Model `claude-haiku-5-5`, effort medium, prompt `prompts/extract_profile.md` (recorded hash 33d83d9445b3..., see `llm_profile/README.md`), JSON
  schema `schema/profile.schema.json`. The three configs differ only in their output and cache folders.
- Limits (`profile:`): 8 elements, 12 flows, 6 contexts, 4 stakeholders, 5 risks, evidence quotes up to 200 characters.
- Each answer is validated against the schema and normalised; an invalid answer is requested once more
  (`retries_on_invalid: 1`). Invalid answers go to `invalid_profiles.jsonl`.
- aiid-409 was rejected in all three runs: an element rationale exceeded the schema's 300-character limit.
- Outputs: `output_prompt_v2{,_r2,_r3}/profiles/`; caches `cache_prompt_v2{,_r2,_r3}/`.

### 1c. Integration of the three runs

```
.venv/bin/python -I profile_kg/integrate_runs.py            # design: docs/profile_integration.md
.venv/bin/python -I profile_kg/classify_agents.py --config=profile_kg/llm_profile/config_prompt_v2_cc.yaml \
    staging/profiles/integrated_20261217/profiles.jsonl staging/profiles/integrated_20261217/agent_kinds.csv
```

- Lifting (`grouping/signature.py`, `Signer`): each element becomes its BEAM anchor class plus the risk-relevant
  markers, e.g. `Data[PersonalData]`; two answers agree when their lifted workflows are identical.
- Tier A (at least two answers agree, 1,897 records): a rule keeps the agreeing answer closest to all answers.
  Tier B (agree only without markers and agents, 387) and tier C (no agreement, 216): a Sonnet 5.5 judge (Claude
  Code CLI, effort medium, cache `cache_integration_judge/`) reads the record and picks the best-supported answer.
  One record had a single answer. Decided by rule 1,898, by the judge 603.
- All three runs give the same lifted workflow for 879 records (35%); at least two for 1,897 (76%).
- Risks, context values and stakeholders: kept when a majority of the record's answers name them.
- Agent kinds (not in the paper): each Agent element is classified as human or AI (Haiku 5.5 through Claude Code),
  so grouping can mark AI agents (`Agent[AIAgent]`): 1,435 agents, 74 AI.
- Output, frozen: `staging/profiles/integrated_20261217/` (2,501 profiles, `MANIFEST.json`, `INTEGRATION.md`).

### 1d. Alignment to the AIRISP release

```
.venv/bin/python -I profile_kg/retype.py --all
.venv/bin/python -I profile_kg/retype.py --ids=avid-AVID-2026-R0496 --issue-max=600 --out=profile_kg/data/retype_fix_R0496
```

- Element classes by rule (`RULES` in `retype.py`, crosswalk `profile_kg/crosswalk/airkg_to_airisp_draft.csv`);
  old classes kept per element (`airkg_classes`).
- One Haiku 5.5 call per record (effort low, cache `profile_kg/cache_retype/`): the AIRISP application context
  values (at most one per class, two RegulatoryContexts) and up to 3 Capabilities, existing values only, and
  refinements of elements to subclasses of classes they already have. Workflows, evidence and risks unchanged.
- Ontology: the AIRISP snapshot of upstream commit 2448d9e with local patches and extension (since merged into
  `ontology/new_design/` as PR #13; the run's vocabulary is kept in `profile_kg/vocab/`). A re-run with the merged
  ontology gives other prompts, so it would not hit the cache.
- 2,491 API calls, $3.25. Output in `profile_kg/data/retype_all/`, frozen by hand (no script) together with the
  R0496 fix as `staging/profiles/integrated_20261217_airisp/` (`MANIFEST.json`).

## 2. Pattern mining

Inside `pattern_shapes.py` (step 3): `grouping()` and `pattern_render.export_data()`.

- `grouping()` runs `grouping.whole_system.whole_system_groups` on the 2,501 aligned profiles with the AIRISP
  settings of `airisp_grouping.py` (`SETTINGS`, `DIMENSIONS`; types from `airisp_grouping.prepare`, AI agents
  from `agent_kinds.csv`), minimum support 1 and `risk_support=1`.
- Candidates: every lifted system in three branches: architecture (AR-), application context values (AP-),
  both (CO-). An incident supports a candidate when its system contains it (embedding up to subclasses and
  narrower context values); a candidate becomes a pattern with each risk named by an incident whose system is
  exactly the candidate (its explicit incidents).
- Statistics per pattern and risk (`export_data`): support `s` (incidents containing the pattern), `k` (of these,
  incidents naming the risk), share `k/s`, lift `(k/s)/(n_ρ/N)` with `N` = 2,501 profiles and `n_ρ` the profiles
  naming the risk. Specific: lift ≥ 3 and `k` ≥ 3 (`SPECIFIC` in `pattern_render.py`), computed on the exact lift.
- The failure point of a pattern (`manifestsAt`): the most voted template element among its explicit incidents
  (`failure_node`).
- Result: 3,815 candidate patterns (540 / 1,429 / 1,846), of which 3,798 carry at least one risk
  (540 / 1,421 / 1,837); 12,064 pattern-risk pairs covering 123 risks; 2,327 specific pairs covering 78 risks,
  median lift 5.0, median support 12. Examples: AR-028 with nonconsensual use 174 of 187, lift 4.04;
  CO-265 8 of 8, lift 4.34 (`n_ρ` = 576).
- The public patterns page uses another run of the same grouping (minimum 2, `docs/experiments/group_whole_system_example.py`);
  the KG uses minimum 1.

## 3. RDF and shapes

```
.venv/bin/python -I profile_kg/flatten.py            # profiles -> data/rdf_all/tables/*.csv
.venv/bin/python -I profile_kg/map.py                # tables -> cases.nt / cases.ttl (RML, Morph-KGC) + SHACL
.venv/bin/python -I profile_kg/pattern_shapes.py --all   # RiskPatterns + shapes -> data/pattern_shapes/
```

- `flatten.py` makes every IRI (base `https://w3id.org/airisp/data/`) and applies every rule;
  `mappings/profiles.rml.ttl` says which column becomes which triple. AIID records become `AIIncident`, AVID
  records `AISystemAssessment`; a finding has no status of its own (the case type says how it is known). Profiles without
  elements are skipped (`tables/skipped.csv`: 4, e.g. false claims of using AI).
- `map.py` validates the cases with AIRISP's shapes plus the extension shapes (`validation.txt`).
- Result: 2,497 cases (1,831 incidents, 666 assessments), 6,443 findings of 123 risks, 185,961 triples, conforms.
- `pattern_shapes.py --all` writes `patterns.ttl` (12,064 RiskPatterns with template, statistics and
  `prov:wasDerivedFrom` the findings), `shapes.ttl` (one SHACL-SPARQL shape per pair) and `patterns_data.json`
  (the same table for the page). The mapping from pattern to shape is `pattern_render.render`, rules M0-M9 in
  [system_to_shacl.md](system_to_shacl.md) (section 5); the paper's Table "Mapping of a risk pattern" is the same.
- Severity: `sh:Warning` for specific pairs, `sh:Info` for the rest (the paper's table shows only the warning).
- One shape, with its check: `pattern_shapes.py --pattern=CO-265 --risk=atlas-nonconsensual-use --check`
  flags exactly its 8 member systems among the 2,497.

### 3b. The KG

```
.venv/bin/python -I profile_kg/build_kg.py [--validate]   # -> data/kg/airisp-kg.nt, instances.nt, stats.md, MANIFEST.json
```

AIRISP-KG is built here, separately from the repository's main build (`scripts/`, `make`, `build/`), and uses
none of its data: the ontology layer (AIRISP from `ontology/new_design/` with its BEAM alignment), `cases.nt` and
`patterns.ttl` go into one sorted N-Triples file. `stats.md` lists triples per part, instances per class and
dangling IRIs; `--validate` runs the integrity shapes (AIRISP's and the extension's) on the whole KG; AIRISP's
`PatternDetectionShape` is left out, since it would match all 12,064 patterns against all 2,497 systems.
`--sample=N [--seed=S]` (alone, no build) checks N random pattern shapes: each shape's query on each system must
find exactly the pattern's support, including its evidence systems (seconds to about a minute per shape).
The gzipped profiles, KG and shapes are in `profile_kg/release/` (see its README for regenerating the rest).

## 4. Choosing which shapes to run

```
.venv/bin/python -I profile_kg/select_shapes.py --specific [--kind=...] [--catalogue=...] [--validate=DATA.ttl]
```

Filters on the patterns' statistics (specific, kind, minimum support, minimum incidents naming the risk, minimum
lift, risks, catalogues), as a SPARQL query over `patterns.ttl`; also a SPARQL UPDATE that deactivates the other
shapes in a store. The page in `profile_kg/shapes_page/` (`render.js`) gives the same selection and the same
bytes in the browser. See [system_to_shacl.md](system_to_shacl.md), section 6.

## Reproducibility

- Model answers are cached with model, version and the hashes of prompt and schema: `profile_kg/llm_profile/cache_*`
  (1b, 1c) and `profile_kg/cache_retype/` (1d). Back them up; never delete them.
- `llm-profile --replay ...` answers from the cache only and stops at the first miss (no API key, no cost);
  `retype.py` and `integrate_runs.py` reuse their caches the same way.
- Steps 2 and 3 are byte-identical between runs (checked with different `PYTHONHASHSEED`s);
  `profile_kg/tests/test_shapes_page.py` checks that the page's JavaScript gives the same bytes and selections
  (skipped without Node or the generated data).

## Differences between the paper and the code (2026-12-18)

- Pattern count: the paper says "3,815 patterns: 540 architectural, 1,429 application, 1,846 combined"; those are
  the candidates. 3,798 of them (540 / 1,421 / 1,837) carry a risk and appear in `patterns.ttl`.
- M0: the paper's table gives every shape `sh:Warning`; the code uses `sh:Info` for non-specific pairs.
- M8: the code's message also names the risk id and the lift, e.g. `Potential risk "Nonconsensual use"
  (atlas-nonconsensual-use): the system contains risk pattern CO-265 (8 of 8 incidents with this pattern name the
  risk; lift 4.3). In the pattern it manifests at p5 (Data[PersonalData]).`
- Agent kinds (1c) are not in the paper.
- The paper's todo on aiid-409: rejected in all three runs because an element rationale exceeded the schema's
  300-character limit.
- Not automated: freezing `retype_all` into `staging/profiles/integrated_20261217_airisp/`.
