# llm-motif

Proposes risk motifs from AI incidents (AIID) and vulnerability records (AVID). A risk motif is an AI architecture pattern (elements and how they connect) that indicates a risk. An LLM describes each incident as an AI system, and incidents with the same architecture are grouped. The LLM then generalises each group into a motif. Every motif is checked with SHACL against the incidents and reviewed by people. Only accepted motifs enter the knowledge graph.

Inputs are `staging/incidents.csv`, `staging/risks.csv` and the ontology files named in `config/pipeline.yaml`. Settings are in `config.yaml`.

## Terms and outputs

| Term | Meaning |
| --- | --- |
| Profile | One incident described as an AI system: elements (data, model, process, agent) typed by ontology classes, `uses`/`produces`/`participatedIn` flows, contexts, affected stakeholders and up to 3 risks, with evidence quotes. |
| Group | Profiles with the same element kinds and either the same top risk (general group, at least `min_support` = 5 incidents) or one shared context value (specific group, at least `specific_min_support` = 8 incidents). |
| Support | The number of incidents in a group. In a motif, the incidents it was written from. |
| Risk motif | A group generalised by the LLM: elements, flows, required contexts, one risk and the element(s) where the risk is located. ID `M-NNNN`, stable across runs. |
| Boxology | Structure rule: every process uses and produces data or a model. Data and models connect only through a process, and every agent takes part in a process. |
| Match | A system matches a motif when `MotifDetectionShape` (SHACL, in `shapes.ttl`) finds its elements, flows, contexts and risk location in the system. |
| Vote | One reviewer's accept or reject on one item. An item's status (accepted, rejected, contested, pending) is computed from all votes with quorum `review.min_reviewers` and threshold `review.threshold` (2/3). The adjudicator decides contested items. |

| Output | Content |
| --- | --- |
| `output/profiles.jsonl` | One profile per incident |
| `output/groups.csv` | All groups, their support and whether they were sent to the LLM |
| `output/motifs.jsonl` | Proposed motifs |
| `output/check.csv` | Per motif: own incidents matched (`6 of 7`), other incidents matched, broader motifs with the same risk |
| `output/extensions.csv`, `output/accepted_motif_flags.csv` | New incidents that match accepted motifs; accepted motifs to review again |
| `output/review_sheet_<name>.csv` | Items to review: new motifs, new sources, risk affects stakeholder, risk leads to risk, new context values |
| `output/adjudication.csv` | Contested items for the adjudicator |
| `staging/review_votes.csv`, `staging/motif_versions.jsonl` | Every vote and every reviewed motif version (append-only; the source of truth) |
| `staging/accepted_motifs.ttl` | Reviewed knowledge as RDF, derived from the two files above on every `apply`. Holds motifs, `ak:affects` and `ak:leadsTo` links, new context values and the AI systems behind each motif. Do not edit by hand. |

## Commands

Install once from the repository root, then set `ANTHROPIC_API_KEY` in the environment or in `.env`:

```bash
.venv/Scripts/python -m pip install -e extractor/llm_mitigation -e extractor/llm_motif
```

Run from `extractor/llm_motif`:

| Step | Command | LLM calls |
| --- | --- | --- |
| 1. Profile incidents | `llm-motif run --stage profile` | one per incident |
| 2. Group profiles | `llm-motif group` | none |
| 3. Abstract motifs | `llm-motif run --stage abstract` | one per group |
| 4. Check motifs | `llm-motif check` | none |
| 5. Export review sheets | `llm-motif review-export --reviewer NAME` | none |
| 6. Preview the outcome (optional) | `llm-motif review-status --review A.csv --review B.csv` | none |
| 7. Apply reviews | `llm-motif apply --review A.csv --review B.csv` | none |
| 8. Rebuild the KG | `python -m scripts.run map merge validate site` (from the repository root) | none |

Options and helpers:

- `--model NAME` overrides the model in `config.yaml`.
- `--per-source aiid=N --per-source avid=N` limits the incidents per source.
- `run --stage profile --dry-run` writes the prompts to `output/prompts_preview/` without calling the API.
- `estimate --stage profile` prints the number of calls, the tokens and the cost.
- `all --limit N` runs steps 1–5 on a pilot and asks before each paid step.
- `review-export --include-accepted` also lists every motif already in the KG.
- `export-systems` writes all profiles as AI systems to `output/incident_systems.ttl` (not reviewed, not in the KG).

LLM answers are cached, so reruns without changes cost nothing.
