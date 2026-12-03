# llm-motif

Proposes `RiskMotif`s from AI incidents (AIID) and vulnerability records (AVID). Only risk motifs accepted by a reviewer input to the graph.

Reads `staging/incidents.csv`, `staging/risks.csv` and the ontology and shapes files from `config/pipeline.yaml`. Writes to `output/`, `cache/` and, via `apply`, the review log and `staging/accepted_motifs.ttl` (the reviewed knowledge as RDF; `python -m scripts.run map` copies it to `build/accepted_motifs.nt`).

## Install

Reuses the code of llm-mitigation.

```
.venv/Scripts/python -m pip install -e extractor/llm_mitigation -e extractor/llm_motif
```

Requires `ANTHROPIC_API_KEY`.

## Steps

| Step | Command | Does | API calls |
|---|---|---|---|
| 1 | `llm-motif run --stage profile` | Per incident: the system as an architecture (elements typed by ontology classes, `uses`/`produces` flows between processes and data/models, `participatedIn` from agents to processes, contexts, affected stakeholders, failure point), up to 3 risks from a TF-IDF shortlist, and the cause -> effect sequence between those risks when the report states one (`risk_chain`). Evidence quotes are checked against the incident text. | one per incident |
| 2 | `llm-motif group` | General groups: same top risk and the same element kinds (`min_support`). Element classes are compared at the top level (Data, Model, Process, Agent), with personal data kept apart (PersonalData and its subclasses): an LLM and a neural network both count as Model. Specific groups: same element kinds and one context value (`specific_min_support`), parent is the general group sharing most incidents. Deterministic. Each group sent to the LLM gets a readable ID (see below). The abstraction may still use specific classes when all incidents of a group share them. | none |

**Boxology.** Every profile and motif must read input -> process -> output: each process `uses` and `produces` at least one data or model element; every data or model element is used or produced by a process (data and models never link to each other directly, and processes never link to each other: the output of one is the input of the next); every agent takes part in a process. Answers that break this are retried once, then skipped. The same rules are SHACL shapes in `shapes.ttl`, so the KG is validated against them too.
| 3 | `llm-motif run --stage abstract` | Per group: a generalised motif with common superclasses, a role label per element, needed contexts and a manifest condition. Specific motifs build on their general motif (architecture and context checked). | one per group |
| 4 | `llm-motif check` | Converts profiles and motifs to workflows and runs `MotifDetectionShape`. A good motif matches all its own incidents; `matches_other_incidents` shows how widely it applies. Motifs already accepted in `staging/` are tested too: incidents they match that are not yet their sources go to `output/extensions.csv`. | none |
| 5 | `llm-motif review-export --reviewer NAME [--xlsx] [--include-accepted]` | Writes `output/review_sheet_<name>.csv` with the open items (see *Review model*). Without `--reviewer`: `output/review_sheet.csv`. | none |
| 6 | `llm-motif review-status --review A.csv --review B.csv` | Optional dry run: outcome per row in `output/review_status.csv`, contested rows in `output/adjudication.csv`, Fleiss' kappa. Writes nothing to `staging/`. | none |
| 7 | `llm-motif apply --review A.csv [--review B.csv ...]` | Adds the votes to the review log and re-derives the accepted tables in `staging/`; then run `python -m scripts.run map merge validate`. | none |

### Review model

Reviews arrive at different times, repeatedly, and experts may change their minds. The pipeline therefore stores **votes**, not decisions, and computes the status of every item from all votes with one deterministic function (`accepted.py`). Two files in `staging/` are the source of truth, both append-only:

- `review_votes.csv`: every vote ever cast (item, item version, reviewer, role, decision, time, incidents seen, note, risk location, replacement);
- `motif_versions.jsonl`: every reviewed version of a motif. A motif version is a hash of what it claims (risk, elements, relations, contexts, risk location; not its wording). A changed motif is a new version; old versions are kept.

`staging/accepted_motifs.ttl` is **derived** from these two files on every `apply` and written as RDF directly: the motifs were already reviewed, so there is no table or mapping step in between. It holds the motifs (active and deprecated), their sources, the reviewed risk links, accepted new context values and the evidence systems. Reviewer identities and supporting-incident lists stay in the review log, not in the KG. Do not edit the file by hand.

**Items.** A sheet row is a vote on one item: a motif (`new motif`, or `review accepted motif` for a motif in the KG), a source incident of an accepted motif (`add incident to accepted motif`), a risk -> stakeholder pair (`risk affects stakeholder`), a cause -> effect pair of risks (`risk leads to risk`), or a context value the LLM proposed (`new context value`).

**Controlled vocabulary.** Context values come from `contexts.ttl` and form a hierarchy (`skos:broader`); tasks follow the PAIR-AI task facet (adapted from OECD 2022 and DPV-AI 2.3). A required value is met by the same or a narrower value, so a motif requiring `perception_and_recognition` matches a system with `object_detection` (in `MotifDetectionShape` and in the `check` pre-filter). The LLM may propose a new value only with a `broader` parent of the same class; `new context value` rows (in the same sheet, offered from `new_context.min_support` profiles or when a candidate motif needs the value) let reviewers accept it and correct the parent in `linked_to`. Accepted values enter the KG with `skos:broader`; `ContextValueShape` rejects values outside `contexts.ttl` without a parent.

**Reasons.** Profiles give a one-sentence `rationale` for every element, relation, context value, stakeholder, failure point and risk-chain link; motifs for the generalisation, each required context and the risk location. They are in the `llm_reasons` column of the sheet and, for accepted motifs, in `rdfs:comment` (the "Why" part of the motif page).

**Evidence systems.** When a motif is accepted, the AI systems and workflows of its source incidents (profiles without quotes) are stored with the motif version; active motifs bring them into `staging/accepted_motifs.ttl` as `ak:AISystem` + `ak:AIWorkflow`, linked with `motif prov:wasDerivedFrom system` and `ak:source` to the incident, marked as an LLM extraction, not a verified architecture. `llm-motif export-systems` writes all profiled incidents as systems to `output/incident_systems.ttl` (evaluation dataset; not reviewed, not in the KG).

**Status of an item** at its current version, with quorum *q* (`review.min_reviewers`) and threshold θ (`review.threshold`, default 2/3):

1. per reviewer, the latest vote on that version counts; a `reject` no longer counts once the item has incidents the reviewer had not seen (new evidence reopens it); an `accept` keeps counting;
2. the latest adjudicator vote, if newer than every counted reviewer vote, decides;
3. otherwise, with *n* counted votes: fewer than *q* -> **pending**; accept share >= θ -> **accepted**; reject share >= θ -> **rejected**; otherwise -> **contested** (listed in `output/adjudication.csv`; the adjudicator fills `adjudicator` and `final_decision`, and the next `apply` records that as an adjudicator vote).

**In the KG.** Accepted items are in the KG. A motif that was in the KG and is no longer accepted stays as **deprecated** (`owl:deprecated`, `prov:invalidatedAtTime`, and `dct:isReplacedBy` / `dct:replaces` when the rejecting votes name a replacement in `replaced_by`); it is never deleted. *Hysteresis*: a motif in the KG that becomes contested stays active (shown as `accepted (contested)`) until a majority rejects it or the adjudicator decides. `MotifDetectionShape` ignores deprecated motifs; in the pipeline a deprecated motif is not detected by `check`, gets no `add incident` rows, is not a reference for specific motifs, and its group is not proposed again (`groups.csv`: `no (deprecated, ...)`). The site marks it.

**Properties.** The status depends only on the votes, not on when or in which order sheets arrive, nor on how often `apply` runs (an identical vote is not stored twice). The KG at any time can be rebuilt from the log up to that time.

**What the sheet offers.** Motifs that are pending, contested or reopened by new incidents (`previously_rejected` shows the void rejections); motifs in the KG with an automatic flag from `check` (`output/accepted_motif_flags.csv`: `risk_missing`, `invalid_structure`, `sources_not_matched`, `covered_by_newer`) that no vote has addressed yet; with `--include-accepted`, every motif in the KG (accept = keep or reinstate, reject = deprecate). For a `review accepted motif` row, `accept` keeps the motif and `reject` deprecates it.

**Extending accepted motifs.** When new incidents arrive, rerun profile, group, abstract and check. Incidents that fit an accepted motif come out as `add incident to accepted motif` rows; accepting one adds an `ak:source`. Only incidents profiled for the first time *after* the motif was accepted are offered (baseline: `staging/profiled_incidents.csv`).

**Risk affects stakeholder.** Each profile names up to 4 affected stakeholders. `risk affects stakeholder` rows pair the top risk of an incident with an **existing** `Stakeholder` it names, when at least `affects.min_support` incidents (default 2) support the pair; quotes are in `llm_notes`. Accepted pairs become `risk ak:affects stakeholder` in `staging/accepted_motifs.ttl`. Stakeholders the LLM proposed as `new` are never offered for the KG (they can contain personal names); they are listed in `output/new_stakeholder_proposals.csv` for the team.

**Risk leads to risk.** When an incident report states that one of its risks led to another (for example misinformation that led to physical harm), the profile records it in `risk_chain` with a quote. `risk leads to risk` rows offer each cause -> effect pair stated in at least `leads_to.min_support` reports (default 2), in the same review sheet; `linked_to` holds the effect risk. Accepted pairs become `risk ak:leadsTo risk`. Accepted pairs become `risk ak:leadsTo risk` in `staging/accepted_motifs.ttl`.

The `reviewer` column of an accepted motif lists who accepted it (plus `adjudicated by <name>`); reviewer names stay in `staging/` and are not mapped to the KG. `review-status` reports Fleiss' kappa and the number of rejects without a `review_note`. The design draws on event sourcing, last-writer-wins merging (CRDTs), the Delphi method and Dawid–Skene label aggregation; see the project notes for references.

### Motif IDs

A group is recognised by a hash of its grouping key, which is stable across runs. The first time a group is sent to the LLM it gets a readable ID: `M-0001`, `M-0002`, ... in the order groups are first sent, for general and specific motifs alike. Motifs are independent of each other; for a specific motif, the general motif it was derived from is recorded in `general_motif_id` (in `groups.csv`, the review sheet and `staging/motif_ids.csv`), not in the ID. `staging/motif_ids.csv` keeps the hash -> ID mapping, so an ID never changes and is never reused; numbers of groups that were proposed but not accepted leave gaps. The ID is the motif's IRI (`.../motif/M-0001`) and `ak:identifier`.

### Columns

| File | Column | Meaning |
|---|---|---|
| review sheet | `review_item` | `new motif`, `add incident to accepted motif`, `risk affects stakeholder` or `review accepted motif` |
| review sheet | `linked_to` | the existing stakeholder of a `risk affects stakeholder` row, or the effect risk of a `risk leads to risk` row |
| review sheet | `version` | the motif version the vote is about (do not edit) |
| review sheet | `proposed_change`, `replaced_by` | why a motif is offered again; on a `reject`, the motif that replaces it (editable) |
| review sheet, groups | `motif_level`, `general_motif_id` | general or specific; the general motif a specific one builds on |
| review sheet | `specific_for_context` | the context value a specific motif adds |
| review sheet | `architecture` | `inputs -> [process] -> outputs`, elements as `role (Class)`; `[!]` marks where the risk appears |
| review sheet | `required_contexts`, `risk_appears_at` | contexts a system must have; the element(s) where the risk is located (`manifestsAt`), as readable text |
| review sheet | `risk_located_at_ids` | the same elements as ids (`m1 m5`). **Editable**: a reviewer who accepts the motif may correct it; the corrected list goes to the KG. Accepting reviewers must agree on it. Ignored on "add incident" rows |
| review sheet | `affected_stakeholders` | people harmed or nearly harmed in the supporting incidents, with how many incidents name them (`employee (2); NEW drivers (1)`); for the reviewer only, not mapped to the KG |
| review sheet, check | `based_on_incidents`, `number_of_incidents` | the incidents the motif was written from |
| review sheet | `few_incidents` | `yes` below `group.min_support_flag` |
| review sheet | `quotes_found_in_text` | element evidence quotes found verbatim in the incident text, e.g. `5 of 8` |
| review sheet, check | `matches_own_incidents` | own incidents the motif matches with `MotifDetectionShape`, e.g. `2 of 2` |
| check | `own_incidents_not_matched` | own incidents it does not match |
| review sheet, check | `matches_other_incidents` | other profiled incidents it matches (how general it is); listed in `all_matched_incidents` |
| review sheet, check | `broader_motif_same_risk` | motifs with the same risk that already match this one; `(accepted)` if accepted |
| review sheet | `previously_rejected` | for a motif rejected in an earlier run: date, note, and the incidents that are new since |
| review sheet | `llm_confidence`, `llm_notes` | the model's confidence and issues |
| groups | `top_risk`, `architecture_classes`, `shared_context` | the grouping key |
| groups | `sent_to_llm` | `yes`, or why the group is not abstracted |

Before a real run: `run --stage profile --dry-run` renders prompts to `output/prompts_preview/`, and `estimate --stage profile` gives calls, tokens and cost. `all --limit 30` runs the chain on a pilot and asks before each API stage.

## Prompts

`prompts/extract_profile.md` and `prompts/abstract_motif.md` give the model the ontology as a fixed schema and forbid new classes or properties. The model returns JSON against a schema with per-call enums (element classes, contexts, shortlisted risks, supporting incidents). The code mints IRIs and checks `uses`/`produces`/`participatedIn` against the ontology's domain and range (only these three are written; the inverses `usedBy`/`producedBy` are never generated); invalid answers are retried once, then skipped and logged. The SHA-256 of both prompts is stored on every profile and motif.

## Licences

AIID is CC BY-SA 4.0 (only incident descriptions and classifications are used), AVID is MIT. Profiles and proposals quote incident text and are git-ignored. Accepted motifs are published as `build/accepted_motifs.nt` under CC BY-SA 4.0.

## Model

Default `claude-sonnet-5-5`; override with `--model`. Effort is `medium` for profiles and `high` for abstraction (`config.yaml`). Responses are cached, so reruns cost nothing.
