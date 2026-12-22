# llm-motif

Proposes risk motifs from AIID incidents and AVID reports. A risk motif is an AI architecture pattern that indicates a risk. The LLM describes each incident as an AI system (profile); profiles with the same architecture are grouped; the LLM generalises each group into a motif. Motifs are checked with SHACL and reviewed by people; only accepted motifs enter the KG.

Inputs: `staging/incidents/incidents.csv`, `staging/risks/risks.csv`, the AIRKG ontology files in `airkg_snapshot/pipeline.yaml` (set through `AIRKG_PIPELINE_CONFIG`, which the `llm-motif` command defaults to the snapshot). Settings: `config.yaml`; the runs of the paper: `config_prompt_v2*.yaml`, see [docs/pipeline.md](../../docs/pipeline.md).

## Terms

| Term | Meaning |
| --- | --- |
| Profile | One incident as an AI system: typed elements, flows, contexts (exactly one Task), affected stakeholders, up to 3 risks, with evidence. |
| Group | Profiles with the same element kinds and the same top risk (architectural, ≥ `min_support`) or one shared context value (application, ≥ `application_min_support`). Test incidents are never grouped. |
| Motif level | Architectural-context-based: no application context. Application-context-based: adds a context value and must indicate a different risk. |
| Motif checks | A motif must match ≥ `min_group_matched` of its group and ≤ `max_match_share` of all training profiles. |
| Vote | One reviewer's accept or reject; status follows `review.min_reviewers` and `review.threshold`. |

## Outputs

| Path | Content |
| --- | --- |
| `output/profiles/` | `profiles.jsonl`, `profile_log.csv`, `invalid_profiles.jsonl` |
| `output/groups/groups.csv` | Groups, support, sent to the LLM or not |
| `output/motifs/` | `motifs.jsonl`, `motif_log.csv`, `invalid_motifs.jsonl` |
| `output/check/` | `check.csv`, `extensions.csv`, `accepted_motif_flags.csv` |
| `output/review/` | `review_sheet_<name>.csv`, `adjudication.csv`, `review_status.csv` |
| `output/evaluation/` | `evaluation_summary.json`, per-motif and per-detection CSVs |
| `staging/motifs/` | `review_votes.csv`, `motif_versions.jsonl` (append-only), `accepted_motifs.ttl` (written by `apply`) |

## Commands

Install from the repository root: `.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation -e profile_kg/llm_motif`. Set the API key in the environment or `.env`.

| Step | Command (from `profile_kg/llm_motif`) | LLM calls |
| --- | --- | --- |
| 1 | `llm-motif run --stage profile` | one per incident |
| 2 | `llm-motif group` | none |
| 3 | `llm-motif run --stage abstract` | one per group |
| 4 | `llm-motif check` | none |
| 5 | `llm-motif evaluate` | none |
| 6 | `llm-motif review-export --reviewer NAME` | none |
| 7 | `llm-motif apply --review A.csv --review B.csv` | none |
| 8 | `python -m scripts.run map merge validate site` (repository root) | none |

Options:

- `model.profile`, `model.abstract`: model per stage; `--model` sets both.
- `provider`: `anthropic` or `openai` (OpenAI or any OpenAI-compatible server). Settings in the `openai:` block; SDK: `pip install -e "profile_kg/llm_mitigation[openai]"`.
- `--per-source SOURCE=N`: `aiid`, `avid`, `aiid-gmf`, `aiid-nogmf`; seeded random sample with `scope.sample: random`.
- `concurrency`: parallel profile calls (abstract stays sequential).
- `--replay`: cache only, stops at the first miss (no key, no cost).
- `estimate --stage S`, `run --dry-run`, `review-status`, `export-systems`.

Answers are cached; reruns cost nothing. Each answer records provider, model, model version, settings and prompt hash. Keep `server_side_fallback: false` for paper runs.

## Run recipe

Before a fresh run, move `staging/motifs/*` to an archive so motif IDs start at `M-0001`.

```bash
llm-motif --per-source aiid-gmf=80 --per-source aiid-nogmf=80 --per-source avid=40 estimate --stage profile
llm-motif --per-source aiid-gmf=80 --per-source aiid-nogmf=80 --per-source avid=40 run --stage profile
llm-motif group
llm-motif run --stage abstract
llm-motif check
llm-motif evaluate
llm-motif review-export --reviewer NAME
```

## Evaluation

`evaluation.test_fraction` holds out a seeded share of AIID incidents with MIT labels. They are profiled without their MIT labels as candidates and never grouped. `evaluate` detects motifs on them: **strict** when the motif risk is one of the incident's MIT subdomains (directly or via `exactMatch`/`closeMatch`), **lenient** when it is in the same MIT domain (also `broadMatch`/`relatedMatch`). Results are reported per subset.
