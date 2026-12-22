# Risk Pattern Construction

A risk pattern  is derived from many incident reports that show the same risk in systems built the same way, and it has to pass fixed rules before it enters the graph. This page describes the steps in plain words. The commands and settings are in [`profile_kg/llm_motif/README.md`](../profile_kg/llm_motif/README.md).

## The steps

| Step | Who | What happens |
| --- | --- | --- |
| 1. Extraction | language model | For each incident report, describe the AI system involved: its elements, their connections, its contexts and the catalogue risks the report shows |
| 2. Check of the systems | second language model | Compare every part of each description with the report. Parts the report does not support are removed, or the whole system is excluded |
| 3. Grouping | program | Put systems with the same risk and the same kinds of elements into one group |
| 4. Abstraction | language model | For each group that is large enough, write one candidate pattern: what the systems have in common |
| 5. Pattern validation | program | Count how many workflows each candidate matches. A candidate that matches more than 30 % of all workflows, or fewer than half of the workflows of its own group that were shown, fails |
| 6. Pattern rules | program | Decide every remaining candidate by fixed rules (below) and set its evidence workflows |
| 7. Audit of the judge | people | Rate a sample of workflows without seeing the verdicts of the model, to measure how far the check of step 2 can be trusted |

The second language model in step 2 comes from a different model family than the one that writes the descriptions and candidates. People set the rules and audit the check; they do not decide single patterns.

## The rules for a candidate pattern

The rules are applied in this order. All numbers are counted on the workflows outside the test split.

| Rule | A candidate stays when |
| --- | --- |
| 1. Bounds | it passes the pattern validation of step 5 |
| 2. Lift above 1 | the risk is reported more often in the workflows the pattern matches than in all workflows |
| 3. Minimum evidence | at least 4 matched workflows report the risk |
| 4. Same structure, same risk | no other candidate has the same structure and the same risk; otherwise the two are merged |
| 5. Narrower pattern | it is not a narrower version of another pattern for the same risk, unless its share of workflows that report the risk is higher |

Two risk entries count as the same risk when they are identical or linked by an exact or close match. The evidence of a pattern is every workflow outside the test split that the pattern matches and that reports the risk.

For every accepted pattern, the effect of removing each of its parts is recorded: the pattern then matches the same workflows, more workflows without becoming less precise, or more workflows and becomes less precise. This is a record only; it does not decide a pattern.

## Artefacts of each run

- Every decision is recorded in `staging/patterns/review_votes.csv` with who made it. The rules appear there as the reviewer `pattern rules`.
- Every version of every pattern is kept in `staging/patterns/pattern_versions.jsonl`.
- The accepted patterns are written to `staging/patterns/accepted_patterns.ttl`, together with the systems they were derived from.
- The outcome of the rules for every candidate, with its matched workflows, share and lift, is in `build/reports/pattern_rules.csv`; the effect of each part is in `build/reports/part_effects.csv`.
- Tables of each step (groups, validation numbers, logs) of this run are in the tag `legacy-llm-motif-refactor`, folder `profile_kg/llm_motif/output/`. Files that contain text of incident reports are not in the repository.

## Current numbers

| | |
| --- | --- |
| Incident reports described | 2,498 |
| Workflows kept after the check | 1,994 |
| Candidate patterns | 162 |
| Patterns accepted | 99 |
| Evidence workflows of the patterns | 1,082 |

## Pattern detections

A fifth of the AI Incident Database reports that carry risk labels from the MIT AI Risk Repository were held back. They were never used to form a pattern. The patterns were then detected on the 254 of these reports that were kept after the check and compared with the labels.

| Measure | Strict | Lenient |
| --- | --- | --- |
| Precision | 0.142 | 0.341 |
| Recall | 0.579 | 0.705 |

*Strict* counts a detection as correct when the pattern's risk is the labelled MIT subdomain, directly or through an exact or close match. *Lenient* also accepts the same MIT domain, or a broad or related match.

Read these numbers as follows. A pattern describes an arrangement in which a risk *can* arise. Many systems have that arrangement without the report being about that risk, which is why precision is low. The labels also name only the main risks of a report, so a correct but secondary risk counts as wrong.

## Limits

- The descriptions of systems are extractions from reports written for the public. A report rarely describes the architecture in detail.
- The patterns cover what gets reported: harm from deployed systems, mostly at the model and its output. Internal steps such as retrieval are hardly covered.
- Only 36 of the 133 catalogue risks have a pattern of their own.
- A group needs a minimum number of systems. Rare risks therefore have no pattern, even when single incidents show them.
