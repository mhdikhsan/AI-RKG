# Validation report

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.
## Summary

**PASS** — 0 errors, 0 warnings.


## 1. Parse

PASS: `build/airisp-core-kg.ttl` parses, 11051 triples.

## 2. OWL consistency (HermiT, bundled with owlready2 0.51)

PASS: consistent=True, unsatisfiable classes=none (HermiT: http://www.w3.org/2002/07/owl#Thing is satisfiable.; 964 named individuals).
Statements with `xsd:date` are left out of this check: the datatype is not in OWL 2, and HermiT stops on it.
Self-test (planted contradiction: a second `airisp:level` on an `airisp:AutonomyLevel`): detected - check is effective.

## 3. SHACL (`ontology/new_design/shapes.ttl`)

Run on the KG plus `build/test/authored_test_data.ttl` and `ontology/new_design/example.ttl` (164 triples: authored example workflows, not part of the KG, used to test pattern detection).

PASS: 0 violations, 0 warnings.

| Severity | Message | Count |
|---|---|---|
| — | none | 0 |

### Risk-pattern detections (`sh:Info`, not counted as errors or warnings): 5

| Workflow | Pattern | Message |
|---|---|---|
| `airisp:question_answering_workflow` | `airisp:pattern1` | Workflow matches risk pattern airisp:pattern1, which indicates risk "Prompt Injection" (airisp:prompt_injection); it manifests at airisp:customer_question. |
| `airisp:question_answering_workflow` | `airisp:pattern1` | Workflow matches risk pattern airisp:pattern1, which indicates risk "Prompt Injection" (airisp:prompt_injection); it manifests at airisp:retrieved_records. |
| `airisp:question_answering_workflow` | `airisp:pattern2` | Workflow matches risk pattern airisp:pattern2, which indicates risk "Sensitive Data Exposure" (airisp:sensitive_data_exposure); it manifests at airisp:answer. |
| `airisp:question_answering_workflow` | `airisp:pattern2` | Workflow matches risk pattern airisp:pattern2, which indicates risk "Sensitive Data Exposure" (airisp:sensitive_data_exposure); it manifests at airisp:retrieved_records. |
| `airisp:question_answering_workflow` | `airisp:pattern3` | Workflow matches risk pattern airisp:pattern3, which indicates risk "Unexplainable Output" (airisp:unexplainable_output); it manifests at airisp:answer. |

## 4. Competency queries (`queries/catalogue/*.rq`)

| Query | Rows | Expected | Result |
|---|---|---|---|
| `cq09_risk_crosswalks.rq` | 108 | — | PASS (not checked) |

## 5. Dangling IRIs

PASS: 0 object IRIs in `https://w3id.org/airisp#` or `https://w3id.org/airisp/` that are never a subject.

## Reused vocabulary IRIs (existence check)

71 of 71 IRIs found in: `sources/_clones/dpv/2.3/dpv/dpv.ttl`, `sources/_clones/dpv/2.3/ai/ai.ttl`, `sources/_clones/dpv/2.3/legal/eu/aiact/eu-aiact.ttl`, `sources/_clones/dpv/2.3/tech/tech.ttl`, `sources/_clones/dpv/2.3/legal/eu/legal-eu.ttl`.

## Errors

none

## Warnings

none
