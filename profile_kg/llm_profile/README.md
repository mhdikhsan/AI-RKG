# llm-profile

Step 1 of the [AIRISP-KG pipeline](../docs/kg_construction.md): a language model describes each AIID incident and AVID report as an AI system (a profile), with typed elements, flows, contexts, stakeholders and up to 5 risks, each with an evidence quote.

## Run

From the repository root: `.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation -e profile_kg/llm_profile`. Set the API key in the environment or `.env`. Create `staging/incidents/incidents.csv` with `make fetch stage`.

| Command (in `profile_kg/llm_profile`) | Model calls |
| --- | --- |
| `llm-profile estimate` | none; calls, tokens, cost |
| `llm-profile run --stage profile --dry-run` | none; writes the prompts |
| `llm-profile run --stage profile` | one per incident |

`--limit N` takes the first N incidents. Options before the command: `--config FILE`, `--model NAME`, `--per-source aiid=N`, `--replay` (cached answers only).

## Configs

| File | For |
| --- | --- |
| `config_prompt_v2.yaml` | run 1 (default) |
| `config_prompt_v2_r2.yaml`, `config_prompt_v2_r3.yaml` | runs 2 and 3: same settings, own output and cache |
| `config_prompt_v2_cc.yaml` | calls through Claude Code, used by `integrate_runs.py` and `classify_agents.py` |

| Setting | Meaning |
| --- | --- |
| `provider` | `anthropic`, `openai` (also compatible servers; install `profile_kg/llm_mitigation[openai]`) or `claude-code` |
| `scope` | sources, record classes, sample |
| `shortlist` | how many risks the prompt offers |
| `profile` | limits for elements, flows, contexts, risks |
| `concurrency` | parallel calls |
| `evaluation.test_fraction` | share of labeled AIID incidents held out, when `mit_guidance` is off or `mit_hold_out_test` is on |

## Output

| Path | Content |
| --- | --- |
| `output*/profiles/` | `profiles.jsonl`, `raw_profiles.jsonl` (answers as returned), `profile_log.csv`, `invalid_profiles.jsonl` |
| `output*/prompts_preview/profile/` | prompts of `--dry-run` |
| `cache*/` | every answer; a rerun with the same prompt, model and settings makes no calls |

## Prompt and ontology

The prompt is `prompts/extract_profile.md`; its classes and values come from `airkg_snapshot/`, the predecessor of AIRISP. Changing either makes the cached answers unusable.

Each output row records the hash of the prompt file. Rows with `33d83d9445b3…` used the same prompt text as `489e8de4a6c2…`; the older hash also covered a second file that was never sent.
