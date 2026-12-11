# llm-motif

Proposes risk motifs from AIID incidents and AVID reports. A risk motif is a recurring combination of an architectural context and application contexts that indicates one catalogued risk.

The stages, in this order:

1. **Incident extraction** (LLM): one extracted AI system per incident record.
2. **Judge of the extracted AI systems** (second LLM): every element, flow, application context and risk is checked against the incident record.
3. **Grouping** (no LLM): systems with the same risk and architecture, or the same application context.
4. **Abstraction** (LLM): one candidate motif per group.
5. **Motif validation** (no LLM): how many systems each candidate matches.
6. **Judge of the candidate motifs** (second LLM): every candidate is checked against written criteria.
7. **Expert review** (people): a blind audit of a sample, and the decision on candidates the judge left unclear.

Only accepted motifs enter the KG.

Inputs: `staging/incidents/incidents.csv`, `staging/risks/risks.csv`, the ontology files in `config/pipeline.yaml`. Settings: `config.yaml` (the run in the paper; J1 and J2 have their own model and provider under `model.judge_systems`, `model.judge`, `judge.systems_provider`, `judge.provider`). `config_fake.yaml` runs the mechanics without an API. `--out DIR` writes a trial run to `DIR/output` and `DIR/staging`.

## Rules

| Rule | Where |
| --- | --- |
| The model uses only listed classes and vocabulary values. It cannot propose new terms. | schema, prompts |
| An extracted AI system has at most one Task and at most one Domain. | `core.py` |
| A system is excluded when the judge finds an element, a flow or its main risk not supported. An application context, a further risk or a failure point that is not supported or unclear is removed from the system. An unclear element, flow or main risk stays, and the system is marked (`judge.unclear`). | `judge.system_decision` |
| A group goes to abstraction with at least `group.min_support` systems (architectural) or `group.application_min_support` (application). Test incidents are never grouped. | `stages.group_profiles` |
| A group larger than `group.max_profiles_per_call` is shown as a seeded sample (`group.sample_seed`). | `stages.shown_systems` |
| Abstraction retries only answers with a wrong form. It never rewrites a candidate because of its match numbers. | `stages.run_motifs` |
| Motif validation fails when a candidate matches more than `motif_checks.max_match_share` of the training systems, or fewer than `motif_checks.min_group_matched` of the systems it was shown. Failed candidates are kept and marked. | `check.validation` |
| A candidate is accepted when all criteria pass, rejected when motif validation or a criterion fails, and left to a person when a criterion is unclear. | `judge.motif_decision` |
| Of two candidates that describe the same condition, the stronger one is kept: a C5 fail counts only against an accepted motif or a stronger candidate that is not rejected. Stronger means motif validation passed, then more matching systems. | `judge.resolve_distinctness` |
| The run stops when the provider fails (budget, rate limit, server, connection). Answers so far are cached. | `stages.call` |

## Acceptance criteria for a candidate motif

| Criterion | Question | Decided by |
| --- | --- | --- |
| C1 Evidence | Does the motif agree with the evidence systems: are its elements and flows in them, and is none missing that they report? | judge |
| C2 Risk fit | Do the incident records of the evidence report the indicated risk as the catalogue describes it? | judge |
| C3 Necessity | Does the motif have every element and application context the risk needs, and none it does not need? | judge |
| C4 Specificity | Does the motif match at most `max_match_share` of the training systems? | motif validation |
| C5 Distinctness | Is the condition different from every motif with the same or a mapped risk? | judge |
| C6 Architecture-determined | Does the risk follow from the architecture and context, not only from the intent of an actor or the content of an output? | judge |

The judge is recorded in the review log as a reviewer with the role `judge`. A person who disagrees adds a vote of their own; the item is then contested and goes to adjudication.

## Outputs

| Path | Content |
| --- | --- |
| `output/profiles/` | `profiles.jsonl` (extracted AI systems), `profile_log.csv`, `invalid_profiles.jsonl`, `shortlists.csv` |
| `output/judge/` | `system_judgements.csv` (one row per judged part), `judged_systems.jsonl` (systems used from here on), `motif_judgements.csv` (one row per candidate) |
| `output/groups/groups.csv` | Groups, number of systems, sent to the LLM or not |
| `output/motifs/` | `motifs.jsonl` (candidate motifs), `motif_log.csv`, `invalid_motifs.jsonl` |
| `output/check/` | `check.csv` (motif validation numbers), `extensions.csv`, `accepted_motif_flags.csv` |
| `output/review/` | `review_sheet_<name>.csv` (one for the judge, one per person), `adjudication.csv`, `review_status.csv` |
| `output/audit/` | `audit_sheet_<what>_<name>.csv`, `audit_<what>_summary.json`, `audit_<what>_disagreements.csv` |
| `output/evaluation/` | `evaluation_summary.json`, per-motif and per-detection CSVs |
| `staging/motifs/` | `review_votes.csv`, `motif_versions.jsonl` (append-only), `accepted_motifs.ttl` (written by `apply`) |

File and option names still use `profile` for an extracted AI system.

## Commands

Install from the repository root: `.venv/Scripts/python -m pip install -e extractor/llm_mitigation -e extractor/llm_motif`. Set the API keys in the environment or `.env`.

| Step | Command (from `extractor/llm_motif`) | LLM calls |
| --- | --- | --- |
| 1 | `llm-motif run --stage profile` | one per incident record |
| 2 | `llm-motif judge-systems` | one per extracted AI system |
| 3 | `llm-motif group` | none |
| 4 | `llm-motif run --stage abstract` | one per group |
| 5 | `llm-motif check` | none |
| 6 | `llm-motif judge-motifs` | one per candidate motif |
| 7 | `llm-motif apply --review output/review/review_sheet_judge-<model>.csv` | none |
| 8 | `llm-motif audit-sample --what systems --reviewer A --reviewer B` (also `--what motifs`) | none |
| 9 | `llm-motif audit-compare --what systems --sheet A.csv --sheet B.csv` | none |
| 10 | `llm-motif review-export --reviewer NAME`, then `apply` (candidates the judge left unclear) | none |
| 11 | `llm-motif evaluate` | none |
| 12 | `python -m scripts.run map merge validate site` (repository root) | none |

Do the blind audit (8, 9) before step 10, because the review sheet of step 10 shows the verdicts of the judge.

Options:

- `model.profile`, `model.abstract`, `model.judge`: model per stage; `--model` sets all. Use a judge from another model family. `judge.provider` sets another provider for the judge.
- `judge.systems: false` skips step 2; grouping then uses every extracted AI system.
- `provider`: `anthropic` or `openai` (OpenAI or any OpenAI-compatible server). Settings in the `openai:` block; SDK: `pip install -e "extractor/llm_mitigation[openai]"`.
- `--per-source SOURCE=N`: `aiid`, `avid`, `aiid-gmf`, `aiid-nogmf`; seeded random sample with `scope.sample: random`.
- `shortlist.mode`: `hybrid` (all risk names, descriptions for the TF-IDF top `k_risks`), `top_k` or `all`; `shortlist.scorer`: `tfidf` or `bm25`.
- `--replay`: cache only, stops at the first miss (no key, no cost).
- `estimate --stage S`, `run --dry-run`, `review-status`, `export-systems`.

Answers are cached; reruns cost nothing. Each answer records provider, model, model version, settings and prompt hash. Keep `server_side_fallback: false` for paper runs.

## Audit by people

- Extracted AI systems: `judge.system_audit_count` of the judged systems, seeded. One row per element, flow, application context and risk; verdict `supported`, `not_supported` or `unclear`.
- Candidate motifs: `judge.motif_audit_fraction` of the judged candidates, at least `judge.motif_audit_min`, all when there are at most `judge.motif_audit_all_up_to`. Half from the accepted and half from the rejected candidates. One row per criterion; verdict `pass`, `fail` or `unclear`. The sheet shows the same evidence as the judge saw (at most `judge.max_evidence_systems`), with the text of the incident record and the extracted AI system.
- The sheets do not show the verdicts of the judge. `audit-compare` reports the share judged correct per reviewer, and agreement and Cohen's kappa between the people and with the judge.

## Small test run

Before a fresh run, empty `staging/motifs/` so motif IDs start at `M-0001`.

```bash
llm-motif --per-source aiid-gmf=40 --per-source aiid-nogmf=40 --per-source avid=20 run --stage profile
llm-motif judge-systems
llm-motif group
llm-motif run --stage abstract
llm-motif check
llm-motif judge-motifs
```

## Evaluation

`evaluation.test_fraction` holds out a seeded share of AIID incidents with MIT labels. They are extracted without their MIT labels as candidates and never grouped. `evaluate` detects motifs on them: **strict** when the motif risk is one of the incident's MIT subdomains (directly or via `exactMatch`/`closeMatch`), **lenient** when it is in the same MIT domain (also `broadMatch`/`relatedMatch`). Results are reported per subset.
