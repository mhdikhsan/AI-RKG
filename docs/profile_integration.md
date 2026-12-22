# Integrating three profile runs into one dataset

Status: built 17 Dec 2026 (`profile_kg/integrate_runs.py`), output in `profile_kg/llm_profile/output_prompt_v2_integrated/profiles/`.
Decision 17 Dec: the Sonnet judge decides tier B as well as tier C (section 10).

## 1. Why

The same prompt and model (Haiku 5.5, API, prompt "#1–#3 + #7") were run three times over all 2,502 incidents.
The runs disagree often:

| | Incidents |
|---|---|
| Profiled in all three runs | 2,497 |
| Same lifted workflow in all 3 runs | 879 (35%) |
| Same lifted workflow in at least 2 of 3 runs | 1,897 (76%) |
| All three workflows different | 600 (24%; 527 AIID, 73 AVID) |
| Same risk set in all 3 runs | 1,122 (45%) |

A pattern–risk row from a single run reappears in a repeat run only about 70–75% of the time.
The integrated dataset keeps, for each incident, the answer that the runs agree on, and votes on the risks.
Its purpose is one dataset whose content is reproducible, not one more sample.

## 2. Inputs

| Run | Config | Profiles | Cache |
|---|---|---|---|
| 1 | `profile_kg/llm_profile/config_prompt_v2.yaml` | `output_prompt_v2/profiles/profiles.jsonl` | `cache_prompt_v2/` |
| 2 | `config_prompt_v2_r2.yaml` | `output_prompt_v2_r2/profiles/profiles.jsonl` | `cache_prompt_v2_r2/` |
| 3 | `config_prompt_v2_r3.yaml` | `output_prompt_v2_r3/profiles/profiles.jsonl` | `cache_prompt_v2_r3/` |

Each profile is a normalised, validated Haiku answer: elements, flows, failure point, issues, contexts,
affected stakeholders, risks and risk chain.

## 3. Comparing answers

Two signatures are computed for each answer, with the grouping's own code, so "same" means the same thing
as in grouping:

- **Workflow signature.** The lifted workflow: `profile_graph` (anchors plus markers, with the marker aliases
  such as LLM → GenerativeModel), then `merge_twins`, then the canonical form `canon`. AI-agent marks are not
  part of it; agents are classified later, once, on the integrated set.
- **Skeleton signature.** The same graph with every marker removed and every Agent node and its edges dropped.
  It is the structure of the AI system's processes and data only.

**Similarity** between two answers is the Jaccard overlap of their lifted node labels plus their lifted edges
(source label, relation, target label), each as a multiset. It is used only to choose among candidates.

## 4. Tiers

Each incident gets exactly one tier, from the answers it has (three for almost all incidents):

| Tier | Condition | Candidates | Who decides | Incidents |
|---|---|---|---|---|
| **A, `full`** | At least 2 answers have the same workflow signature | The answers with that signature | Rule | 1,897 |
| **B, `skeleton`** | Not A; at least 2 answers have the same skeleton signature | All answers (the agreeing ones are the rule's candidates) | Sonnet judge | 387 |
| **C, `none`** | No agreement at either level | All answers | Sonnet judge | 216 |

- An incident with only two answers follows the same rules over two answers.
- An incident with one answer is tier `single` and keeps that answer.
- An incident with no answer (aiid-409, rejected in all three runs) is left out and listed in the report.

## 5. Choosing the representative answer

The representative is one complete answer from one run. It is never edited or merged.

**Tier A (rule).** Among the candidates, take the one with the highest total similarity to all the other
answers of that incident, including the non-candidates. Ties: the higher share of evidence quotes found in the
text, then the lower run number. The choice is deterministic.

**Tiers B and C (Sonnet judge).** Sonnet picks, among all answers, the answer that best describes what the text supports.

- Model `claude-sonnet-5-5`, through the `claude-code` provider (plan usage; no API credits).
- Input: the incident title and the same text Haiku received, then the three answers in a compact form
  (elements with type, markers, name and evidence quote; flows; failure point). Risks, contexts and stakeholders
  are left out, since they are voted separately.
- The answers are labelled A, B, C in an order shuffled with a seed taken from the incident ID, so that a
  position preference cannot favour one run.
- Instruction: prefer the workflow whose every element and flow is supported by the text, which invents no
  element, uses the right process types, and whose markers (personal data, generative model and so on) the
  text justifies. Missing a supported element is a fault, but adding an unsupported one is worse.
- Output, as a JSON schema: `choice` (A, B or C) and a short `rationale`.
- Calls go through the pipeline's cache, so a re-run replays the same choices; raw judge answers are kept.
- If the judge call fails twice, the rule from tiers A and B is applied to all answers (medoid), flagged
  `decided_by: medoid-fallback`.

**Spot check (no effect on the data).** The judge is also run on 20 tier B incidents, sampled with a fixed seed.
The report gives how often it picks the same answer as the rule. If it agrees mostly, tier B stays rule-based.

## 6. What comes from where

| Field | Source |
|---|---|
| elements, flows, evidence quotes | Representative |
| failure point and its rationale | Representative (it refers to the representative's element IDs) |
| issues, confidence | Representative |
| **risks** | **Vote** (below) |
| risk chain | Representative's chains whose two risks both survive the vote |
| **contexts** | **Vote** on (class, existing value); a new value counts by its normalised name |
| **affected stakeholders** | **Vote** on the existing stakeholder value |

**Voting rule.** A value is kept when a majority of the incident's answers name it: at least 2 of 3, or 2 of 2.
Its text (rationale, confidence, evidence) is taken from the representative if it names the value, otherwise from
the lowest-numbered run that does. Each kept value records its vote count.

**Empty vote.** If no risk reaches a majority, the representative's risks are kept and the incident is flagged
`risks_low_agreement`. Contexts and stakeholders follow the same fallback.

## 7. Output

Folder `profile_kg/llm_profile/output_prompt_v2_integrated/profiles/`:

- `profiles.jsonl`: the same format as a run's profiles, so grouping, provenance, the agent classification and the
  page work unchanged. Each profile carries an extra `integration` record:
  `tier`, `answers_available`, `representative_run`, `decided_by` (`rule`, `sonnet` or `medoid-fallback`),
  `workflow_votes`, `risk_votes`, `risks_low_agreement`.
- `raw_profiles.jsonl`: the representative's raw answer before normalisation.
- `integration_report.csv`: one row per incident with tier, chosen run, decider and vote counts.
- `judge_log.csv` and `raw_judge.jsonl`: the Sonnet calls, their choices and rationales.

The script is `profile_kg/integrate_runs.py`. It is local apart from the judge calls, and it changes none of
the pipeline code.

## 8. After integration

1. Classify agents once on the integrated set (about 1,250 short Haiku calls, about $0.20).
2. Group the integrated set: all tiers, or tiers A and B only, as a comparison.
3. Rebuild the page with the tier of each incident and the provenance line naming the three runs and the judge.
4. Check against the three separate groupings: which integrated pattern–risk rows occur in at least 2 of the 3.

## 9. Open points

- Whether the grouping should exclude tier C, or only mark it.
- Whether the judge should also cover tier B, depending on the spot check.
- The provenance line must state that Sonnet chose the answer for tier C (Haiku still wrote every answer).

## 10. Result (17 Dec 2026)

- 2,501 profiles; left out: aiid-409 (rejected in all three runs) and avid-AVID-2025-R0001 (outside the scope).
- Tiers: A 1,897, B 387, C 216, single 1. An earlier estimate of 418 / 182 compared skeletons by elements only;
  the script compares elements and flows.
- Spot check on 20 tier B incidents: the judge agreed with the rule 11/20 and picked outside the agreeing pair 5/20.
  Decision: the judge decides tier B too, among all answers.
- Judge (Sonnet 5.5 through Claude Code, 603 calls): tier B agrees with the rule in 144/387 and picks one of the
  agreeing answers in 296/387; tier C agrees with the medoid in 79/216 (about chance). Chosen runs are spread evenly
  (tier B 133 / 117 / 137, tier C 70 / 77 / 69), so no run or position bias shows.
- Decided by: rule 1,898 (tier A and single), Sonnet 603. Representative run: 1,580 / 622 / 299; run 1 leads because
  tier A ties go to the higher evidence share, then the lower run number (same workflow either way).
- Risk vote fell back to the representative's risks in 2 incidents.
- Judge cost: plan usage (about $3.69 at API Sonnet prices for 367 new calls, plus the 236 earlier ones).
