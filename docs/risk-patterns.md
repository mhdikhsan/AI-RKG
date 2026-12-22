# Risk Pattern Construction

A risk pattern is an arrangement of system components, usage contexts, or both, that occurs in reported incidents together with a risk. This page describes the steps in plain words. The commands, settings and models are in [`profile_kg/docs/kg_construction.md`](../profile_kg/docs/kg_construction.md).

## The steps

| Step | Who | What happens |
| --- | --- | --- |
| 1. Description | language model | For each incident report, describe the AI system involved: its elements, their connections, its contexts and the catalogue risks the report shows. This is done three times |
| 2. Integration | program and a second language model | Keep one of the three descriptions. If at least two agree, a rule picks one of them; if not, a second model reads the report and picks the best-supported one |
| 3. Alignment | program and language model | Express the descriptions in the terms of the AIRISP ontology |
| 4. Pattern mining | program | Take the arrangement of every described system as a candidate pattern, and find all systems that contain it |
| 5. Statistics | program | For every pattern and every risk reported with it, count the incidents and compute the lift |
| 6. RDF and shapes | program | Write each pair of pattern and risk as a `RiskPattern` with its evidence, and as a SHACL shape that detects it in a system description |

Only steps 1 to 3 use language models. People do not decide single patterns.

## Three kinds of patterns

| Identifier | Requires |
| --- | --- |
| `AR-` | an architecture: elements and their connections |
| `AP-` | application contexts, such as a domain or a task |
| `CO-` | both |

A system contains a pattern when it has all its elements, connections and context values. A more specific class or a narrower context value also counts.

## The numbers of a pattern

| Number | Meaning |
| --- | --- |
| Support | incidents whose system contains the pattern |
| Reporting incidents | those of them that report the risk (`prov:wasDerivedFrom`) |
| Share | reporting incidents divided by support |
| Lift | share divided by the share of the risk among all incidents. Above 1: the risk is reported more often with this pattern than in general |

A pattern is **specific** for a risk when its lift is at least 3 and at least 3 incidents report the risk.

## Current numbers

| | |
| --- | --- |
| Incident cases in the graph | 2,497 |
| Patterns with at least one risk | 3,798 |
| Pairs of pattern and risk (`RiskPattern`) | 12,064 |
| Risks with a pattern | 123 of 133 |
| Specific pairs | 2,327, covering 78 risks |

## Limits

- The descriptions of systems are extractions from reports written for the public. A report rarely describes the architecture in detail.
- The patterns cover what gets reported: harm from deployed systems.
- Many patterns rest on few incidents. Use the number of reporting incidents and the lift to choose which ones to consider.
- A pattern describes an arrangement in which a risk was reported. It does not show that the arrangement causes the risk.

## Earlier patterns

Until 22 December 2026 the catalogue graph also held 99 patterns of an earlier extraction with other rules. They are in the tag `legacy-llm-motif-refactor`, in `staging/patterns/`.
