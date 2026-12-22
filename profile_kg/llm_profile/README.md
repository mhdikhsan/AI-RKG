# llm-profile

Called `llm-motif` until 22 December 2026.

Step 1 of the AIRISP-KG pipeline: a language model describes each AIID incident and AVID report as an AI system (a profile). The later steps (integration of the runs, alignment to AIRISP, pattern mining, RDF, shapes) are the scripts in `profile_kg/`, see [../README.md](../README.md).

Inputs: `staging/incidents/incidents.csv`, `staging/risks/risks.csv`, the AIRKG ontology files in `airkg_snapshot/pipeline.yaml` (set through `AIRKG_PIPELINE_CONFIG`, which the `llm-profile` command defaults to the snapshot). Settings: `config_prompt_v2.yaml` (default), `_r2` and `_r3` for the three runs of the paper, `_cc` for the calls through Claude Code; see [docs/pipeline.md](../../docs/pipeline.md).

A profile is one incident as an AI system: typed elements, flows, contexts (exactly one Task), affected stakeholders, up to 5 risks from a shortlist, with evidence quotes.

## Outputs

| Path | Content |
| --- | --- |
| `output*/profiles/` | `profiles.jsonl`, `raw_profiles.jsonl` (answers before normalisation), `profile_log.csv`, `invalid_profiles.jsonl` |
| `output*/prompts_preview/profile/` | the prompts of `run --dry-run` |

## Commands

Install from the repository root: `.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation -e profile_kg/llm_profile`. Set the API key in the environment or `.env`.

| Command (from `profile_kg/llm_profile`) | LLM calls |
| --- | --- |
| `llm-profile --config config_prompt_v2.yaml run --stage profile` | one per incident |
| `llm-profile --config config_prompt_v2.yaml run --stage profile --dry-run` | none |
| `llm-profile --config config_prompt_v2.yaml estimate` | none |

Options:

- `model.profile`: the model; `--model` overrides it.
- `provider`: `anthropic`, `openai` (OpenAI or any OpenAI-compatible server; SDK: `pip install -e "profile_kg/llm_mitigation[openai]"`) or `claude-code`.
- `--per-source SOURCE=N`: `aiid`, `avid`, `aiid-gmf`, `aiid-nogmf`; seeded random sample with `scope.sample: random`.
- `concurrency`: parallel profile calls.
- `--replay`: cache only, stops at the first miss (no key, no cost).
- `evaluation.test_fraction`: a seeded share of AIID incidents with MIT labels whose labels are kept out of the shortlist.

Answers are cached; reruns cost nothing. Each answer records provider, model, model version, settings and prompt hash. The prompt hash covers `prompts/extract_profile.md` and is now `489e8de4a6c2…`. The records of the paper runs carry `33d83d9445b3…`, which also covered `abstract_motif.md`, a prompt of the removed motif stages (in the tag `paper-extraction-2026-12-17`). The text sent to the model and the cache keys are the same, so the caches of the paper runs stay valid. Keep `server_side_fallback: false` for paper runs.

The earlier motif stages (group, abstract, check, evaluate, review, apply) are in the tag `paper-extraction-2026-12-17`; the paper uses the grouping in `profile_kg/grouping/` instead.
