# KG construction

From incident reports to AIRISP-KG. Commands run from the repository root; on Windows use `.venv/Scripts/python` instead of `.venv/bin/python`.

| Step | What | Code | Model |
| --- | --- | --- | --- |
| 0 | risks, mitigations, incident tables | `make all` | none |
| 1a | risk shortlist per record | `llm_profile` | none |
| 1b | description, three runs | `llm_profile` | Haiku 5.5 |
| 1c | integration, agent kinds | `integrate_runs.py`, `classify_agents.py` | Sonnet 5.5, Haiku 5.5 |
| 1d | alignment to AIRISP | `retype.py` | Haiku 5.5 |
| 2, 3 | pattern mining, RDF, shapes | `flatten.py`, `map.py`, `pattern_shapes.py` | none |
| 3b | the KG | `build_kg.py` | none |
| 4 | choice of shapes | `select_shapes.py`, `shapes_page/` | none |

Steps 0 and 2 to 4 are deterministic: the same input gives the same bytes. In step 1 every model answer is cached.

## 0. Tables

`make fetch stage` creates `staging/risks/risks.csv` and `staging/incidents/incidents.csv`, which the later steps read. See [Pipeline](../../docs/pipeline.md).

## 1. System descriptions

### 1a. Risk shortlist

Runs inside step 1b. Settings: `shortlist:` in the config.

- TF-IDF ranks the IBM and OWASP risks against the record text; the prompt shows the best 20 (`k_risks`).
- MIT: the record's own MIT classification in AIID, otherwise the best 10 MIT risks (`mit_k`).
- `scope:` selects the records: AIID incidents, and AVID records of the classes ATLAS Case Study, Third-party Report and LLM Evaluation.

### 1b. Description, three runs

```sh
cd profile_kg/llm_profile
llm-profile --config config_prompt_v2.yaml    run --stage profile
llm-profile --config config_prompt_v2_r2.yaml run --stage profile
llm-profile --config config_prompt_v2_r3.yaml run --stage profile
```

The three configs differ only in their output and cache folders. Without separate caches, runs 2 and 3 would return the answers of run 1.

- Prompt: `prompts/extract_profile.md`. Answer format: `schema/profile.schema.json`.
- An answer that does not fit the schema is requested once more, then written to `invalid_profiles.jsonl`.
- Output: `output_prompt_v2{,_r2,_r3}/profiles/`.

Test first with `run --stage profile --dry-run` (writes the prompts) and `estimate` (cost); neither calls a model.

### 1c. Integration

```sh
.venv/bin/python -I profile_kg/integrate_runs.py [--dry-run] [--no-judge]
```

Two answers agree when their workflows are the same after lifting (see [Pattern to SHACL](system_to_shacl.md#lifting)).

| Tier | Condition | Who decides |
| --- | --- | --- |
| A | at least two answers agree | rule: the agreeing answer closest to all answers |
| B | they agree only without markers and agents | Sonnet 5.5 |
| C | no agreement | Sonnet 5.5 |

- The chosen answer is kept whole; answers are never merged.
- Risks, contexts and stakeholders are kept when a majority of the answers name them. If no risk has a majority, the risks of the chosen answer stay.
- Sonnet sees the record and the answers in shuffled order, through the Claude Code CLI (`config_prompt_v2_cc.yaml`). `--no-judge` uses the rule instead.
- Output: `llm_profile/output_prompt_v2_integrated/profiles/`. Each profile has an `integration` entry with tier, chosen run and votes.

Copy the output folder to `staging/profiles/integrated_20261217/`, where the next steps read it. Then mark each agent as human or AI:

```sh
.venv/bin/python -I profile_kg/classify_agents.py      # writes agent_kinds.csv next to the profiles
```

### 1d. Alignment to AIRISP

```sh
.venv/bin/python -I profile_kg/retype.py --all         # try it with --ids=aiid-1014 --dry-run
```

- Element classes are translated by rule (`RULES` in `retype.py`, `crosswalk/`).
- One Haiku call per record chooses AIRISP context values and capabilities, and refines elements to subclasses. Workflow, evidence and risks do not change.
- Output: `profile_kg/data/retype_all/profiles.jsonl`.

Copy `profiles.jsonl` and `agent_kinds.csv` to `staging/profiles/integrated_20261217_airisp/`, the input of steps 2 and 3.

## 2. Pattern mining

Runs inside `pattern_shapes.py`; code in `grouping/`, settings in `airisp_grouping.py`.

- Every lifted system is a candidate in three branches: architecture (`AR-`), application contexts (`AP-`), both (`CO-`).
- A system supports a candidate when it contains it, with subclasses and narrower context values.
- A candidate becomes a pattern with each risk reported by an incident whose system is exactly the candidate.
- For each pattern and risk: support `s`, reporting incidents `k`, share `k/s`, lift `(k/s)/(n/N)`, where `n` of all `N` descriptions report the risk. Specific: lift ≥ 3 and `k` ≥ 3.
- `manifestsAt` is the element most often named as the failure point.

## 3. RDF, shapes and the KG

```sh
.venv/bin/python -I profile_kg/flatten.py               # descriptions -> tables
.venv/bin/python -I profile_kg/map.py                   # tables -> cases.nt, with SHACL validation
.venv/bin/python -I profile_kg/pattern_shapes.py --all  # patterns.ttl, shapes.ttl
.venv/bin/python -I profile_kg/build_kg.py --validate   # airisp-kg.nt
```

- `flatten.py` makes all IRIs and applies all rules; `profile_kg/mappings/profiles.rml.ttl` only says which column becomes which triple.
- AIID records become `AIIncident`, AVID records `AISystemAssessment`. Records that describe no AI system are listed in `skipped.csv`.
- `pattern_shapes.py` writes one `RiskPattern` and one shape per pattern and risk: `sh:Warning` for specific pairs, `sh:Info` for the others. Rules: [Pattern to SHACL](system_to_shacl.md).
- `build_kg.py` joins the ontology, the cases and the patterns. `--sample=N` (alone) checks that `N` random shapes find exactly the systems of their pattern.
- Output: `profile_kg/data/`.

One shape with its check:

```sh
.venv/bin/python -I profile_kg/pattern_shapes.py --pattern=CO-265 --risk=atlas-nonconsensual-use --check
```

## 4. Choice of shapes

`select_shapes.py` filters the shapes by the numbers of their patterns; see [Using the graph](../../docs/using-the-graph.md#check-a-system). `shapes_page/` does the same in the browser.

## Rebuild from the released descriptions

`profile_kg/release/profiles.jsonl.gz` is the output of step 1d, so steps 2 and 3 need no model calls. They read:

| File | From |
| --- | --- |
| `staging/profiles/integrated_20261217_airisp/profiles.jsonl` | unpack `release/profiles.jsonl.gz` |
| `staging/profiles/integrated_20261217_airisp/agent_kinds.csv` | step 1c; **not in the repository** |
| `staging/incidents/incidents.csv` | `make fetch stage` |
| `staging/risks/risks.csv` | in the repository |

## Caches

- Answers are cached by the text sent, the model and its settings, in `llm_profile/cache_*` and `cache_retype/`. A changed prompt, ontology snapshot or model means new calls.
- `llm-profile --replay ...` answers from the cache only and stops at the first missing answer.
- The caches are not in the repository. Back them up; deleting them means paying for the calls again.
