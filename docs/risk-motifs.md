# Risk Motif Construction

A risk motif  is derived from many incident reports that show the same risk in systems built the same way, and it is checked several times before it enters the graph. This page describes the steps in plain words. The commands and settings are in [`extractor/llm_motif/README.md`](../extractor/llm_motif/README.md).

## The steps

| Step | Who | What happens |
| --- | --- | --- |
| 1. Extraction | language model | For each incident report, describe the AI system involved: its elements, their connections, its contexts and the catalogue risks the report shows |
| 2. Check of the systems | second language model | Compare every part of each description with the report. Parts the report does not support are removed, or the whole system is excluded |
| 3. Grouping | program | Put systems with the same risk and the same kinds of elements into one group |
| 4. Abstraction | language model | For each group that is large enough, write one candidate motif: what the systems have in common |
| 5. Motif validation | program | Count how many systems each candidate matches. A candidate that matches almost everything, or too few of its own group, fails |
| 6. Check of the candidates | second language model | Judge each candidate against written criteria |
| 7. Review | people | Audit a sample without seeing the verdicts of the model, and decide the candidates the model left unclear |

The second language model in steps 2 and 6 comes from a different model family than the one that writes the descriptions and candidates.

## The criteria for a candidate motif

| Criterion | Question |
| --- | --- |
| Evidence | Does the motif agree with the systems it was derived from? |
| Risk fit | Do the incident reports really show the indicated risk, as the catalogue describes it? |
| Necessity | Does the motif contain everything the risk needs, and nothing it does not need? |
| Specificity | Is the motif narrow enough, so that it does not match most systems? |
| Distinctness | Is it different from the other motifs for the same or a mapped risk? |
| Architecture-determined | Does the risk follow from how the system is built and used, not only from what someone intends to do with it? |

A candidate is accepted when all criteria pass, rejected when one fails, and left to a person when one is unclear.

## Artifat for each run

- Every decision is recorded in `staging/motifs/review_votes.csv` with who made it. The checking model appears there as a reviewer with the role `judge`.
- Every version of every motif is kept in `staging/motifs/motif_versions.jsonl`.
- The accepted motifs are written to `staging/motifs/accepted_motifs.ttl`, together with the systems they were derived from.
- Tables of each step (groups, validation numbers, logs) are in `extractor/llm_motif/output/`. Files that contain text of incident reports are not in the repository.

## Current number ontology

| | |
| --- | --- |
| Incident reports described | 2,496 |
| Systems kept after the check | 2,160 |
| Motifs accepted | 27 |
| Systems the motifs were derived from | 180 |

## Motif detections

A fifth of the AI Incident Database reports that carry risk labels from the MIT AI Risk Repository were held back. They were never used to form a motif. The motifs were then detected on these 275 reports and compared with the labels.

| Measure | Strict | Lenient |
| --- | --- | --- |
| Precision | 0.130 | 0.390 |
| Recall | 0.404 | 0.589 |

*Strict* counts a detection as correct when the motif's risk is the labelled MIT subdomain, directly or through an exact or close match. *Lenient* also accepts the same MIT domain, or a broad or related match.

Read these numbers as follows. A motif describes an arrangement in which a risk *can* arise. Many systems have that arrangement without the report being about that risk, which is why precision is low. The labels also name only the main risks of a report, so a correct but secondary risk counts as wrong.

## Limits

- The descriptions of systems are extractions from reports written for the public. A report rarely describes the architecture in detail.
- The motifs cover what gets reported: harm from deployed systems, mostly at the model and its output. Internal steps such as retrieval are hardly covered.
- Only 19 of the 133 catalogue risks have a motif of their own.
- A group needs a minimum number of systems. Rare risks therefore have no motif, even when single incidents show them.
